"""The cases whose status differs between two conformance.csv (an earlier run and a later
one), for some engines: python scripts/status_changes.py OLD NEW [engine ...]"""
import csv
import sys

old, new, engines = sys.argv[1], sys.argv[2], set(sys.argv[3:])


def load(p):
    return {(r["engine"], r["mode"], r["suite"], r["case"]): (r["status"], r["detail"][:160], r.get("by_value", ""))
            for r in csv.DictReader(open(p, newline="", encoding="utf-8"))
            if not engines or r["engine"] in engines}


a, b = load(old), load(new)
for k in sorted(b):
    if k in a and (a[k][0] != b[k][0] or b[k][2]):
        print("%s %s %s %s: %s -> %s%s | %s" % (k + (a[k][0], b[k][0], " (by value)" if b[k][2] else "", b[k][1])))
