"""Tests of the equality by value of the judge (harness.rdfcompare.canonical_value,
equal_by_value; harness.conformance.judge, publish; the value fingerprint of
harness.rdfcompare.digest): a literal of the same value in another lexical form valid
for its datatype is accepted and reported; a lexical form the datatype refuses is a
fault.

    python -m unittest discover tests
"""

import os
import shutil
import subprocess
import tempfile
import unittest

from rdflib.namespace import XSD

from harness import conformance, rdfcompare

HAVE_RIOT = os.path.exists(rdfcompare.riot())
HAVE_SCOPES = shutil.which("systemd-run") is not None and subprocess.run(
    ["systemd-run", "--user", "--scope", "-q", "true"], capture_output=True).returncode == 0

D = "<http://www.w3.org/2001/XMLSchema#%s>"


class CanonicalValue(unittest.TestCase):
    def test_same_value(self):
        c = rdfcompare.canonical_value
        self.assertEqual(c("34916", XSD.double), c("3.4916E4", XSD.double))
        self.assertEqual(c("0", XSD.boolean), c("false", XSD.boolean))
        self.assertEqual(c("1", XSD.boolean), c("true", XSD.boolean))
        self.assertEqual(c("01", XSD.integer), c("+1", XSD.integer))
        self.assertEqual(c("1.50", XSD.decimal), c("1.5", XSD.decimal))
        self.assertEqual(c("-0", XSD.integer), "0")
        self.assertEqual(c("INF", XSD.double), c("+INF", XSD.double))

    def test_refused_lexical_forms(self):
        c = rdfcompare.canonical_value
        self.assertIsNone(c("abc", XSD.integer))
        self.assertIsNone(c("1.5", XSD.integer))
        self.assertIsNone(c("TRUE", XSD.boolean))
        self.assertIsNone(c("yes", XSD.boolean))
        self.assertIsNone(c("300", XSD.byte))
        self.assertIsNone(c("-1", XSD.nonNegativeInteger))
        self.assertIsNone(c("1e3", XSD.decimal))
        self.assertIsNone(c(" 1", XSD.integer))
        # a datatype with no canonical form here: left as it is
        self.assertIsNone(c("2020", XSD.gYear))
        self.assertIsNone(c("x", None))


class SharedFilter(unittest.TestCase):
    """The judge and the fingerprints use one set of rules (harness.ntnormalise)."""

    def test_literals_filter(self):
        from harness import ntnormalise as N
        x = "http://www.w3.org/2001/XMLSchema#"
        for lex, t, canon in [("34916", "double", "3.4916E4"), ("3.4916E4", "double", "3.4916E4"),
                              ("0", "boolean", "false"), ("1", "boolean", "true"),
                              ("007", "integer", "7"), ("+5", "unsignedByte", "5"),
                              ("1.50", "decimal", "1.5"), ("0.1", "float", "1.0E-1"),
                              ("0.000", "double", "0.0E0")]:
            l = '<http://e/s> <http://e/p> "%s"^^<%s%s> .\n' % (lex, x, t)
            self.assertEqual(N.literals(l), '<http://e/s> <http://e/p> "%s"^^<%s%s> .\n' % (canon, x, t))
            self.assertEqual(rdfcompare.canonical_value(lex, x + t), canon)
        for lex, t in [("abc", "integer"), ("300", "byte"), ("TRUE", "boolean"), (" 1", "double"),
                       ("1e3", "decimal"), ("-1", "nonNegativeInteger")]:
            l = '<http://e/s> <http://e/p> "%s"^^<%s%s> .\n' % (lex, x, t)
            self.assertEqual(N.literals(l), l)
            self.assertIsNone(rdfcompare.canonical_value(lex, x + t))
        # the IRI part only without --literals
        l = '<http://x/Zo%C3%AB> <http://e/p> "1"^^<' + x + 'integer> .\n'
        self.assertEqual(N.literals(l), l)
        self.assertTrue(N.line(l).startswith("<http://x/Zoë>"))


class DateTimeValues(unittest.TestCase):
    def test_same_value(self):
        c = rdfcompare.canonical_value
        x = "http://www.w3.org/2001/XMLSchema#"
        self.assertEqual(c("2009-10-10T12:12:22.0", x + "dateTime"), c("2009-10-10T12:12:22", x + "dateTime"))
        self.assertEqual(c("2009-10-10T14:12:22+02:00", x + "dateTime"), c("2009-10-10T12:12:22Z", x + "dateTime"))
        self.assertEqual(c("2009-10-10T12:12:22+00:00", x + "dateTime"), "2009-10-10T12:12:22Z")
        self.assertEqual(c("12:00:00.10", x + "time"), "12:00:00.1")
        self.assertEqual(c("2020-01-01-00:00", x + "date"), "2020-01-01Z")
        # with and without a time zone: different values
        self.assertNotEqual(c("2009-10-10T12:12:22", x + "dateTime"), c("2009-10-10T12:12:22Z", x + "dateTime"))

    def test_refused(self):
        c = rdfcompare.canonical_value
        x = "http://www.w3.org/2001/XMLSchema#"
        for lex, t in [("2009-10-10 12:12:22", "dateTime"), ("2009-13-10T12:12:22", "dateTime"),
                       ("2020-02-30", "date"), ("25:00:00", "time"), ("2009-10-10T12:12:22+15:00", "dateTime")]:
            self.assertIsNone(c(lex, x + t), lex)


class Judge(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.case = os.path.join(self.d, "case")
        self.work = os.path.join(self.d, "work")
        os.makedirs(self.case)
        os.makedirs(self.work)

    def tearDown(self):
        shutil.rmtree(self.d)

    def judge(self, got, expected):
        with open(os.path.join(self.case, "output.nq"), "w") as f:
            f.write(expected)
        out = os.path.join(self.work, "out.nq")
        with open(out, "w") as f:
            f.write(got)
        return conformance.judge(self.case, self.work, out)

    def test_same_lexical_form(self):
        t = '<http://e/s> <http://e/p> "34916"^^%s .\n' % (D % "double")
        self.assertEqual(self.judge(t, t), ("PASS", ""))

    def test_pass_by_value(self):
        exp = ('<http://e/s> <http://e/p> "34916"^^%s .\n'
               '<http://e/s> <http://e/q> "0"^^%s .\n' % (D % "double", D % "boolean"))
        got = ('<http://e/s> <http://e/p> "3.4916E4"^^%s .\n'
               '<http://e/s> <http://e/q> "false"^^%s .\n' % (D % "double", D % "boolean"))
        status, detail = self.judge(got, exp)
        self.assertEqual(status, "PASS")
        self.assertTrue(detail.startswith(rdfcompare.VALUE_EQUAL), detail)
        row = conformance.publish({"status": status, "detail": detail})
        self.assertEqual(row["by_value"], "yes")
        self.assertEqual(conformance.publish({"status": "PASS", "detail": ""})["by_value"], "")

    def test_refused_form_is_a_fault(self):
        exp = '<http://e/s> <http://e/p> "1"^^%s .\n' % (D % "integer")
        got = '<http://e/s> <http://e/p> "1.0"^^%s .\n' % (D % "integer")
        self.assertEqual(self.judge(got, exp)[0], "FAIL")

    def test_other_value_fails(self):
        exp = '<http://e/s> <http://e/p> "34916"^^%s .\n' % (D % "double")
        got = '<http://e/s> <http://e/p> "34917"^^%s .\n' % (D % "double")
        self.assertEqual(self.judge(got, exp)[0], "FAIL")

    def test_datatype_still_counts(self):
        # equal by value only within one datatype: a plain literal is no number
        exp = '<http://e/s> <http://e/p> "10"^^%s .\n' % (D % "integer")
        got = '<http://e/s> <http://e/p> "10" .\n'
        self.assertEqual(self.judge(got, exp)[0], "FAIL")


@unittest.skipUnless(HAVE_RIOT and HAVE_SCOPES, "no riot or no systemd scopes")
class ValueDigest(unittest.TestCase):
    def test_value_fingerprint(self):
        d = tempfile.mkdtemp()
        try:
            a, b, c = (os.path.join(d, x) for x in ("a.nt", "b.nt", "c.nt"))
            with open(a, "w") as f:
                f.write('<http://e/s> <http://e/p> "34916"^^%s .\n'
                        '<http://e/s> <http://e/q> "0"^^%s .\n' % (D % "double", D % "boolean"))
            with open(b, "w") as f:
                f.write('<http://e/s> <http://e/p> "3.4916E4"^^%s .\n'
                        '<http://e/s> <http://e/q> "false"^^%s .\n' % (D % "double", D % "boolean"))
            with open(c, "w") as f:
                f.write('<http://e/s> <http://e/p> "34917"^^%s .\n'
                        '<http://e/s> <http://e/q> "false"^^%s .\n' % (D % "double", D % "boolean"))
            da, db, dc = (rdfcompare.digest(x) for x in (a, b, c))
            self.assertNotEqual(da["sha256"], db["sha256"])
            self.assertEqual(da["sha256_value"], db["sha256_value"])
            self.assertNotEqual(da["sha256_value"], dc["sha256_value"])
        finally:
            shutil.rmtree(d)


if __name__ == "__main__":
    unittest.main()
