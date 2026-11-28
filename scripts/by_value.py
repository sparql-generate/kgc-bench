"""The cases that pass only by equality of value (column by_value of a conformance.csv),
per engine and mode: their number per suite, and their list.

    python scripts/by_value.py [results/conformance.csv]
"""
import csv
import sys
from collections import defaultdict

path = sys.argv[1] if len(sys.argv) > 1 else "results/conformance.csv"
cases = defaultdict(list)
total = defaultdict(int)
for r in csv.DictReader(open(path, newline="", encoding="utf-8")):
    key = (r["engine"], r["mode"])
    total[key] += r["status"] == "PASS"
    if r.get("by_value") == "yes":
        cases[key].append((r["suite"], r["case"]))
for key in sorted(total):
    c = cases.get(key, [])
    per = defaultdict(int)
    for s, _ in c:
        per[s] += 1
    print("%-26s %-10s PASS %4d, by value %3d  %s" % (key[0], key[1], total[key], len(c),
          ", ".join("%s %d" % kv for kv in sorted(per.items()))))
    for s, k in sorted(c):
        print("    %s %s" % (s, k))
