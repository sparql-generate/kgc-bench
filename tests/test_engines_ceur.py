"""Tests of the engines of the KGCW Challenge 2026 report (CEUR Vol-4245, paper16;
harness.rmlengines.CEUR_ENGINES): CARML (two evaluators), MappingWeaver-java
without and with RMLViewer, Typhon-RML, and RMLMapper after RMLViewer. Commands
only: nothing is run.

    python -m unittest discover tests
"""

import os
import shutil
import tempfile
import unittest

os.environ["KGC_BENCH_SLICE"] = "agents-kgcbenchtest.slice"
os.environ.pop("KGC_BENCH_MEM_TOTAL", None)

from harness import ROOT, VERSIONS, conformance, rmlengines  # noqa: E402
from harness import engines as E  # noqa: E402
from harness import perf  # noqa: E402

VIEW = """@prefix rml: <http://w3id.org/rml/> .
<http://ex/v> a rml:LogicalView ; rml:viewOn <http://ex/ls> .
"""
NO_VIEW = """@prefix rml: <http://w3id.org/rml/> .
<http://ex/tm> a rml:TriplesMap .
"""


class Pins(unittest.TestCase):
    def test_pinned(self):
        for key in ("CARML_LIBRARY_VERSION", "CARML_JAR_COMMIT", "CARML_VERSION", "JAVA_HOME_CARML", "MAPPINGWEAVER_VERSION",
                    "MAPPINGWEAVER_COMMIT", "RMLVIEWER_VERSION", "RMLVIEWER_COMMIT",
                    "TYPHON_RML_VERSION", "TYPHON_RML_SHA256", "JBANG_VERSION", "JBANG_SHA256",
                    "CAMEL_JBANG_VERSION", "CHIMERA_VERSION"):
            self.assertTrue(VERSIONS.get(key), key)
        # the commits are full SHA-1s, not branch names
        for key in ("CARML_JAR_COMMIT", "MAPPINGWEAVER_COMMIT", "RMLVIEWER_COMMIT"):
            self.assertRegex(VERSIONS[key], r"^[0-9a-f]{40}$")

    def test_camel_jbang_pinned(self):
        # the launcher pins Camel JBang; never the catalog of the HEAD of apache/camel
        text = open(os.path.join(ROOT, "scripts", "typhon", "CamelJBang.java")).read()
        self.assertIn("camel-jbang-core:${camel.jbang.version:%s}" % VERSIONS["CAMEL_JBANG_VERSION"],
                      text)
        sh = open(os.path.join(ROOT, "scripts", "typhon", "typhon.sh")).read()
        self.assertNotIn("camel@apache/camel", sh.split("set -e", 1)[1])
        # no window: headless JVM, no display, downloads in the engines directory
        self.assertIn("unset DISPLAY", sh)
        self.assertIn("-Djava.awt.headless=true", sh)
        self.assertIn('JBANG_DIR="$engines/jbang-home"', sh)
        self.assertIn("-Dmaven.repo.local=$JBANG_REPO", sh)


class Commands(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.work)

    def write(self, text):
        with open(os.path.join(self.work, "mapping.ttl"), "w") as f:
            f.write(text)

    def test_registered(self):
        for engine in rmlengines.CEUR_ENGINES + ("rmlmapper-rmlviewer",):
            self.assertIn(engine, conformance.RML_ENGINES)
            self.assertTrue(conformance.engine_version(engine), engine)
        for engine in ("carml", "carml-reactive", "mappingweaver", "typhon"):
            self.assertIn(engine, E.BY_NAME)
            self.assertIn(engine, perf.ENGINE_ORDER)

    def test_carml(self):
        self.write(NO_VIEW)
        (cmd, stdout), = conformance.rml_steps("carml", self.work, "http://ex/")[0]
        self.assertIsNone(stdout)
        # absolute mapping and output (a bare file name fails), -r its directory
        self.assertEqual(cmd[cmd.index("-m") + 1], os.path.join(self.work, "mapping.ttl"))
        self.assertEqual(cmd[cmd.index("-r") + 1], self.work)
        self.assertTrue(os.path.isabs(cmd[cmd.index("-o") + 1]))
        self.assertIn("--add-opens=java.base/java.nio=ALL-UNNAMED", cmd)
        self.assertEqual(cmd[-2:], ["-b", "http://ex/"])
        self.assertNotIn("-E", cmd)
        (cmd, _), = conformance.rml_steps("carml-reactive", self.work, "http://ex/")[0]
        self.assertEqual(cmd[cmd.index("-E") + 1], "reactive")

    def test_carml_dedup_and_functions(self):
        self.write(NO_VIEW)
        (cmd, _), = conformance.rml_steps("carml-reactive-dedup", self.work, "http://ex/")[0]
        self.assertEqual(cmd[cmd.index("--dedup") + 1], "full")
        self.assertEqual(cmd[cmd.index("-E") + 1], "reactive")
        (cmd, _), = conformance.rml_steps("carml-dedup", self.work, "http://ex/")[0]
        self.assertNotIn("-E", cmd)
        self.assertIn("--dedup", cmd)
        (cmd, _), = conformance.rml_steps("carml", self.work, "http://ex/")[0]
        self.assertNotIn("--dedup", cmd)
        self.assertNotIn("-fd", cmd)
        for engine in rmlengines.CARML_DEDUP_ENGINES:
            self.assertIn(engine, E.BY_NAME)
            self.assertIn(engine, perf.ENGINE_ORDER)
        old = dict(os.environ)
        try:
            os.environ[rmlengines.CARML_FUNCTIONS] = "/s/functions.ttl"
            os.environ["KGC_BENCH_PATCHES"] = "some patch"
            (cmd, _), = conformance.rml_steps("carml", self.work, "http://ex/")[0]
            self.assertEqual(cmd[cmd.index("-fd") + 1], "/s/functions.ttl")
            self.assertTrue(conformance.engine_version("carml").endswith("[patches: some patch]"))
            self.assertNotIn("patches", conformance.engine_version("mappingweaver"))
        finally:
            os.environ.clear()
            os.environ.update(old)

    def test_mappingweaver_stdout(self):
        self.write(NO_VIEW)
        (cmd, stdout), = conformance.rml_steps("mappingweaver", self.work, "http://ex/")[0]
        self.assertEqual(stdout, conformance.OUTPUT)
        self.assertEqual(cmd[-2:], ["-i", "http://ex/"])

    def test_viewer_only_on_views(self):
        for engine in rmlengines.VIEWER_ENGINES:
            self.write(NO_VIEW)
            steps, _ = conformance.rml_steps(engine, self.work, "http://ex/")
            self.assertEqual(len(steps), 1, engine)
            self.write(VIEW)
            steps, _ = conformance.rml_steps(engine, self.work, "http://ex/")
            self.assertEqual(len(steps), 2, engine)
            self.assertTrue(steps[0][0][2].endswith("rmlviewer.py"))
            self.assertIn("mapping_without_views.ttl", steps[1][0])
        # without RMLViewer, the views are read by the engine itself
        steps, _ = conformance.rml_steps("mappingweaver", self.work, "http://ex/")
        self.assertEqual(len(steps), 1)
        steps, _ = conformance.rml_steps("rmlmapper", self.work, "http://ex/")
        self.assertEqual(len(steps), 1)

    def test_typhon(self):
        self.write(NO_VIEW)
        ((cmd, stdout),), out = conformance.rml_steps("typhon", self.work, "http://ex/")
        self.assertEqual(cmd[1], os.path.join(ROOT, "scripts", "typhon", "typhon.sh"))
        self.assertEqual(out, os.path.join(self.work, "output.nq"))
        self.assertEqual(rmlengines.command("typhon", "m.ttl", None, heap="12g")[-1], "12g")

    def test_perf_commands(self):
        job = {"rml_absolute": "/x/m.ttl", "rml_relative": "/x/r.ttl", "data": "/d"}
        cmd = E.BY_NAME["carml"].command(job, self.work, "12g")
        self.assertIn("-Xmx12g", cmd)
        # CARML reads the mapping converted to the RML of the CG (empty cell = NULL)
        self.assertEqual(cmd[cmd.index("-m") + 1], os.path.join(self.work, "mapping-core.rml.ttl"))
        # its relative sources resolved against the data directory
        self.assertEqual(cmd[cmd.index("-r") + 1], "/d")
        self.assertEqual(cmd[cmd.index("-o") + 1], os.path.join(self.work, "out.nt"))
        cmd = E.BY_NAME["mappingweaver"].command(job, self.work, "12g")
        self.assertEqual(cmd[:2], ["sh", "-c"])
        self.assertTrue(cmd[2].endswith("> " + os.path.join(self.work, "out.nt")))
        # MappingWeaver-java: the relative mapping in the working directory (an absolute
        # source path is joined to the mapping's directory)
        self.assertIn(os.path.join(self.work, "mapping-rel.rml.ttl"), cmd[2])
        self.assertEqual(E.BY_NAME["typhon"].output(self.work), os.path.join(self.work, "output.nq"))
        self.assertIn("mapping-core.rml.ttl", E.BY_NAME["typhon"].command(job, self.work, "12g"))


if __name__ == "__main__":
    unittest.main()
