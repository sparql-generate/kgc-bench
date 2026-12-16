"""Harness changes for the RML test suites of 2026-12 (kg-construct, latest commits):
blank nodes as graph names (rml-core RMLTC0035a) and the MySQL script of rml-io
RMLSTC0006a."""
import os
import tempfile
import unittest

from rdflib import Dataset

from harness import database, rdfcompare


def ds(text):
    d = Dataset()
    d.parse(data=text, format="nquads")
    return d


class BlankNodeGraphNames(unittest.TestCase):
    def test_isomorphic_up_to_blank_node_graph_names(self):
        a = ds('<http://e/s> <http://e/p> "1" _:g1 .\n<http://e/s> <http://e/p> "2" _:g2 .\n')
        b = ds('<http://e/s> <http://e/p> "1" _:x .\n<http://e/s> <http://e/p> "2" _:y .\n')
        self.assertTrue(rdfcompare.datasets_isomorphic(a, b)[0])

    def test_different_grouping_of_quads_differs(self):
        a = ds('<http://e/s> <http://e/p> "1" _:g1 .\n<http://e/s> <http://e/p> "2" _:g2 .\n')
        b = ds('<http://e/s> <http://e/p> "1" _:x .\n<http://e/s> <http://e/p> "2" _:x .\n')
        self.assertFalse(rdfcompare.datasets_isomorphic(a, b)[0])


class MySQLScriptOfAModuleCase(unittest.TestCase):
    def case(self, mapping, sql=None):
        d = tempfile.mkdtemp()
        open(os.path.join(d, "mapping.ttl"), "w").write(mapping)
        if sql is not None:
            open(os.path.join(d, "resource.sql"), "w").write(sql)
        return d

    def test_kind_from_the_jdbc_driver(self):
        d = self.case('[] d2rq:jdbcDSN "CONNECTIONDSN"; d2rq:jdbcDriver "com.mysql.cj.jdbc.Driver" .')
        self.assertEqual(database.case_kind("rml-io", "RMLSTC0006a", d), "mysql")

    def test_postgres_by_default(self):
        d = self.case('[] d2rq:jdbcDSN "CONNECTIONDSN"; d2rq:jdbcDriver "org.postgresql.Driver" .')
        self.assertEqual(database.case_kind("rml-io", "RMLSTC0006a", d), "postgres")

    def test_use_statement_removed(self):
        d = self.case("", "USE test;\nCREATE TABLE t (a INT);\n")
        sql = database.case_sql(d, "mysql")
        self.assertNotIn("USE test", sql)
        self.assertIn("CREATE TABLE t", sql)


if __name__ == "__main__":
    unittest.main()
