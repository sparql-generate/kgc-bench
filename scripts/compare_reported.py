"""Per-suite PASS counts of the engines of the KGCW Challenge 2026 report in a
conformance.csv, and the case-by-case differences with the statuses their authors
reported in the challenge sheets (results/ceur/kgcw2026-reported.csv, extracted from
kg-construct/kgc-challenge track_1_conformance).

    python scripts/compare_reported.py results/conformance.csv results/ceur/kgcw2026-reported.csv [engine ...]
"""
import csv
import sys
from collections import Counter, defaultdict

conf, reported = sys.argv[1], sys.argv[2]
engines = sys.argv[3:] or ["carml", "carml-reactive", "mappingweaver", "mappingweaver-rmlviewer",
                           "typhon", "rmlmapper-rmlviewer"]
SUITES = ["rml-core", "rml-io", "rml-cc", "rml-fnml", "rml-lv", "rml-star", "rml-test-cases"]
SHEET = {"RML-Core": "rml-core", "RML-IO": "rml-io", "RML-CC": "rml-cc", "RML-FNML": "rml-fnml",
         "RML-LV": "rml-lv"}

ours = defaultdict(dict)
n, p = Counter(), Counter()
for r in csv.DictReader(open(conf, newline="")):
    if r["engine"] in engines and r["mode"] == "rml":
        ours[r["engine"]][(r["suite"], r["case"])] = (r["status"], r["detail"])
        n[(r["engine"], r["suite"])] += 1
        p[(r["engine"], r["suite"])] += r["status"] == "PASS"
print("%-24s" % "engine" + "".join("%15s" % s for s in SUITES) + "%12s" % "CG total")
for e in engines:
    if e not in ours:
        continue
    cg = sum(p[(e, s)] for s in SUITES[:-1]), sum(n[(e, s)] for s in SUITES[:-1])
    print("%-24s" % e + "".join("%15s" % ("%d/%d" % (p[(e, s)], n[(e, s)])) for s in SUITES)
          + "%12s" % ("%d/%d" % cg))

rep = defaultdict(dict)
for r in csv.DictReader(open(reported, newline="")):
    if r["case"].startswith("EXAMPLE") or r["status"] in ("nan", ""):
        continue
    rep[r["engine"]][(SHEET[r["sheet"]], r["case"])] = (r["status"], r["comment"])
print()
for e in engines:
    re_ = "carml" if e == "carml-reactive" else e
    if e not in ours or re_ not in rep:
        continue
    diff = []
    for k, (st, com) in sorted(rep[re_].items()):
        o = ours[e].get(k)
        if o is None:
            diff.append((k, st, "absent", "", com))
        elif (st in ("PASS", "OK")) != (o[0] == "PASS"):
            diff.append((k, st, o[0], o[1][:110], com[:60]))
    reported_pass = sum(1 for st, _ in rep[re_].values() if st in ("PASS", "OK"))
    print("== %s: reported %d PASS of %d listed; %d differ" % (e, reported_pass, len(rep[re_]), len(diff)))
    for d in diff:
        print("  %-9s %-20s reported %-5s ours %-5s | %s | %s" % (d[0][0], d[0][1], d[1], d[2], d[3], d[4]))
