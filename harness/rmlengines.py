"""The RML engines added on 2026-11-26 (RocketRML, FlexRML, BURP, RMLStreamer)
and ShExML, an engine with a mapping language of its own:
where each one is installed (scripts/fetch_engines.sh, pins of versions.env)
and the command that runs it. Shared by the conformance harness
(harness.conformance, mode rml) and the performance harness (harness.engines).

Each engine runs as its documentation shows, with its default options, except:

- RocketRML has no command line: scripts/rocketrml/rocketrml.js calls its
  parseFile with N-Quads output (toRDF), on the pinned Node.js 20 (its jsonld 5
  does not load on Node.js 22);
- RMLStreamer runs standalone (an embedded local Flink, no cluster), on JDK 11
  (Flink 1.14 does not run on JDK 21), and writes one part file per parallel task
  into a directory (a CSV source) or a single file: merge_parts() concatenates
  them, untimed;
- BURP reads only the RML of the W3C KG-Construct CG (http://w3id.org/rml/): in
  the performance runs, the legacy GTFS mapping is converted to it
  (harness.workloads.to_rml_core), untimed.

``heap`` is the maximum heap given to the Java and Node.js engines in the
performance runs (75 % of the memory limit, as every Java engine); the
conformance runs give none (each runtime's default, as for the other engines).
"""

import os
import re
import shutil

from harness import ENGINES, ROOT, VERSIONS, java

NEW_RML_ENGINES = ("rocketrml", "flexrml", "burp", "rmlstreamer")
# the engines of the KGCW Challenge 2026 report (CEUR Vol-4245, paper16) that the
# benchmark did not measure (scripts/build_ceur_engines.sh): CARML in its two
# evaluators, MappingWeaver-java without and with RMLViewer, Typhon-RML
CEUR_ENGINES = ("carml", "carml-reactive", "mappingweaver", "mappingweaver-rmlviewer", "typhon")
# CARML with its deduplication on (--dedup full: view-level and statement-level), a
# setting, not a patch: by default an unannotated view is not deduplicated, and on
# GTFS-Madrid-Bench scale 1 CARML writes 33.7 million lines for 395 953 triples
CARML_DEDUP_ENGINES = ("carml-dedup", "carml-reactive-dedup")
# CARML's command line registers no FnO implementation (scripts/patches/carml/, carml-jar
# PR): with that patch (KGC_BENCH_PATCHES set by scripts/build_ceur_engines.sh), the
# function descriptions of the rml-fnml suite are given with -fd, as CARML's own test
# harness registers them
CARML_FUNCTIONS = "KGC_BENCH_CARML_FUNCTION_DESCRIPTIONS"


def is_carml(engine):
    return engine.startswith("carml")
# RMLMapper with RMLViewer before it (the KGCW Challenge 2025 entry "RMLMapper supported by
# RML-view-to-CSV", RMLViewer being the successor of RML-view-to-CSV): conformance only
VIEWER_ENGINES = ("mappingweaver-rmlviewer", "rmlmapper-rmlviewer")


def node():
    return os.path.join(ENGINES, "node-v%s-linux-x64" % VERSIONS["NODE_VERSION"], "bin", "node")


def path(engine):
    """The installed artefact of an engine."""
    v = VERSIONS
    return {
        "rocketrml": os.path.join(ENGINES, "rocketrml-%s" % v["ROCKETRML_VERSION"], "node_modules",
                                  "rocketrml"),
        "flexrml": os.path.join(ENGINES, "flexrml-%s" % v["FLEXRML_VERSION"]),
        "burp": os.path.join(ENGINES, "burp-%s.jar" % v["BURP_VERSION"]),
        "rmlstreamer": os.path.join(ENGINES, "RMLStreamer-%s-standalone.jar" % v["RMLSTREAMER_VERSION"]),
        "shexml": os.path.join(ENGINES, "ShExML-%s.jar" % v["SHEXML_VERSION"]),
        "carml": os.path.join(ENGINES, "carml-%s.jar" % v.get("CARML_VERSION", "")),
        "carml-reactive": os.path.join(ENGINES, "carml-%s.jar" % v.get("CARML_VERSION", "")),
        "carml-dedup": os.path.join(ENGINES, "carml-%s.jar" % v.get("CARML_VERSION", "")),
        "carml-reactive-dedup": os.path.join(ENGINES, "carml-%s.jar" % v.get("CARML_VERSION", "")),
        "mappingweaver": os.path.join(ENGINES, "mappingweaver-%s.jar" % v.get("MAPPINGWEAVER_VERSION", "")),
        "mappingweaver-rmlviewer": os.path.join(ENGINES, "mappingweaver-%s.jar"
                                                % v.get("MAPPINGWEAVER_VERSION", "")),
        "typhon": os.path.join(ENGINES, "typhon-rml-%s.jar" % v.get("TYPHON_RML_VERSION", "")),
    }.get(engine, "")


def rmlviewer():
    """[python, rmlviewer.py] of RMLViewer (its venv, RMLVIEWER_PYTHON)."""
    return [os.path.expanduser(VERSIONS.get("RMLVIEWER_PYTHON", "")), "-s",
            os.path.join(ENGINES, "rmlviewer-%s" % VERSIONS.get("RMLVIEWER_VERSION", ""), "src",
                         "rmlviewer.py")]


def jbang():
    return os.path.join(ENGINES, "jbang-%s" % VERSIONS.get("JBANG_VERSION", ""), "bin", "jbang")


def available(engine):
    if engine == "rocketrml" and not os.path.exists(node()):
        return False
    if engine == "rmlmapper-rmlviewer":
        return all(os.path.exists(p) for p in rmlviewer()[::2]) and os.path.exists(
            os.path.join(ENGINES, "rmlmapper-%s.jar" % VERSIONS["RMLMAPPER_VERSION"]))
    if engine == "mappingweaver-rmlviewer" and not all(os.path.exists(p) for p in rmlviewer()[::2]):
        return False
    if engine == "typhon" and not os.path.exists(jbang()):
        return False
    return os.path.exists(path(engine))


def version(engine):
    if engine == "mappingweaver-rmlviewer":
        return "%s + RMLViewer %s" % (VERSIONS.get("MAPPINGWEAVER_VERSION", ""),
                                      VERSIONS.get("RMLVIEWER_VERSION", ""))
    if engine == "rmlmapper-rmlviewer":
        return "%s + RMLViewer %s" % (VERSIONS.get("RMLMAPPER_VERSION", ""),
                                      VERSIONS.get("RMLVIEWER_VERSION", ""))
    if engine == "typhon":
        return "%s (Camel JBang %s, Chimera %s)" % (VERSIONS.get("TYPHON_RML_VERSION", ""),
                                                   VERSIONS.get("CAMEL_JBANG_VERSION", ""),
                                                   VERSIONS.get("CHIMERA_VERSION", ""))
    key = {"rocketrml": "ROCKETRML_VERSION", "flexrml": "FLEXRML_VERSION", "burp": "BURP_VERSION",
           "rmlstreamer": "RMLSTREAMER_VERSION", "shexml": "SHEXML_VERSION",
           "carml": "CARML_VERSION", "carml-reactive": "CARML_VERSION",
           "carml-dedup": "CARML_VERSION", "carml-reactive-dedup": "CARML_VERSION",
           "mappingweaver": "MAPPINGWEAVER_VERSION"}[engine]
    return VERSIONS.get(key, "")


LABEL = {"rocketrml": "RocketRML", "flexrml": "FlexRML", "burp": "BURP",
         "rmlstreamer": "RMLStreamer", "shexml": "ShExML", "carml": "CARML",
         "carml-reactive": "CARML-reactive", "carml-dedup": "CARML --dedup full",
         "carml-reactive-dedup": "CARML-reactive --dedup full", "mappingweaver": "MappingWeaver-java",
         "mappingweaver-rmlviewer": "MappingWeaver-java", "typhon": "Typhon-RML",
         "rmlmapper-rmlviewer": "RMLMapper"}


def java_rmlstreamer():
    return java("JAVA_HOME_RMLSTREAMER")


def node_heap(heap):
    """--max-old-space-size (MB) for a Java-style heap size (12g, 12288m)."""
    m = re.match(r"^(\d+)([kmgKMG]?)$", heap or "")
    if not m:
        return []
    n = int(m.group(1)) * {"k": 1 / 1024, "m": 1, "g": 1024, "": 1 / 2**20}[m.group(2).lower()]
    return ["--max-old-space-size=%d" % n]


# RMLStreamer's parallelism in the performance runs: with its default (one task per
# CPU, 16 here) the local Flink runs out of network buffers on the joins of GTFS
# ("Insufficient number of network buffers: required 17, but only 8 available");
# 8 is the largest power of two that runs. The conformance runs keep the default.
RMLSTREAMER_PARALLELISM = 8


def command(engine, mapping, output, base=None, heap=None, parallelism=None, sources=None):
    """The command that runs an RML engine on a mapping, writing output (for
    RMLStreamer: a directory of part files, see merge_parts); parallelism:
    RMLStreamer's -p; sources: CARML's -r, the directory its relative source paths
    are resolved against (default: the mapping's)."""
    xmx = ["-Xmx" + heap] if heap else []
    if engine == "rocketrml":
        return [node()] + node_heap(heap) + [os.path.join(ROOT, "scripts", "rocketrml", "rocketrml.js"),
                                             path("rocketrml"), mapping, output]
    if engine == "flexrml":
        return [path("flexrml"), "-m", mapping, "-o", output] + (["-b", base] if base else [])
    if engine == "burp":
        return [java()] + xmx + ["-jar", path("burp"), "-m", mapping, "-o", output] + (
            ["-b", base] if base else [])
    if engine == "rmlstreamer":
        return [java_rmlstreamer()] + xmx + ["-jar", path("rmlstreamer"), "toFile", "-m", mapping,
                                             "-o", output] + (["-i", base] if base else []) + (
                                                 ["-p", str(parallelism)] if parallelism else [])
    if is_carml(engine):
        # as in its Dockerfile and the KROWN integration (carml-jar, branch rml-cg):
        # --add-opens for Arrow (DuckDB), the mapping and the output as absolute paths
        # (a bare file name fails: no parent directory), -r the directory of the sources
        # of the legacy RML (a path literal); output N-Quads, its default
        mapping, output = os.path.abspath(mapping), os.path.abspath(output)
        functions = os.environ.get(CARML_FUNCTIONS)
        return [java("JAVA_HOME_CARML"), "--add-opens=java.base/java.nio=ALL-UNNAMED"] + xmx + [
            "-jar", path(engine), "map"] + (["-E", "reactive"] if "reactive" in engine else []) + (
            ["--dedup", "full"] if engine.endswith("-dedup") else []) + (
            ["-fd", functions] if functions else []) + [
            "-m", mapping, "-r", sources or os.path.dirname(mapping), "-o", output] + (
                ["-b", base] if base else [])
    if engine in ("mappingweaver", "mappingweaver-rmlviewer"):
        # its output on the standard output (N-Quads), redirected by the caller
        return [java()] + xmx + ["-jar", path(engine), "-m", mapping] + (["-i", base] if base else [])
    if engine == "typhon":
        # run in the directory of the mapping: route.xml, template.vm, output.nq there
        return ["sh", os.path.join(ROOT, "scripts", "typhon", "typhon.sh"), ENGINES, java(), mapping] + (
            [heap] if heap else [])
    raise ValueError("unknown engine %s" % engine)


def has_logical_view(mapping):
    """Whether a mapping declares an RML-LV logical view (RMLViewer materialises them)."""
    try:
        return "LogicalView" in open(mapping, encoding="utf-8").read()
    except OSError:
        return False


def merge_parts(parts, output):
    """Concatenate the part files that RMLStreamer wrote into the directory
    parts, into output, deleting each part once copied (at GTFS scale 1000 the
    output is tens of GB). RMLStreamer writes a directory of part files for a CSV
    source (one per parallel task), a single file for a JSON or XML source: that
    file becomes output. Returns output, or None when nothing was written."""
    if os.path.isfile(parts):
        os.replace(parts, output)
        return output
    if not os.path.isdir(parts):
        return output if os.path.exists(output) else None
    files = []
    for d, _, fs in os.walk(parts):
        files += [os.path.join(d, f) for f in fs if not f.startswith(".")]
    with open(output, "wb") as out:
        for f in sorted(files):
            with open(f, "rb") as src:
                shutil.copyfileobj(src, out, 1 << 22)
            os.remove(f)
    shutil.rmtree(parts, ignore_errors=True)
    return output
