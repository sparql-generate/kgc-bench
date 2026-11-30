"""Judge again by value the wrong-output rows of a perf.csv whose reference row had no
fingerprint by value when they were measured (Morph-KGC stored before the fingerprints by
value): a row whose digest_value equals the reference's fingerprint by value (harness.perf
value_digest) becomes ok, equivalent "value". Usage:
  KGC_BENCH_RESULTS=<dir> [KGC_BENCH_REFERENCE_RESULTS=<dir>] python scripts/recheck_value.py"""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from harness import RESULTS, perf, rdfcompare  # noqa: E402


def main():
    path = os.path.join(RESULTS, "perf.csv")
    rows = list(csv.DictReader(open(path, newline="")))
    fields = list(rows[0].keys())
    changed = 0
    for x in rows:
        if x["status"] != "wrong-output" or not x.get("digest_value") \
                or "fingerprint differs" not in (x.get("note") or ""):
            continue
        srows = [r for r in rows if r["workload"] == x["workload"]
                 and float(r["scale"]) == float(x["scale"]) and r["status"] == "ok"]
        ref = next((r for n in ("morph-kgc", "sg-java") for r in srows if r["engine"] == n), None) \
            or perf.stored_reference(x["workload"], x["scale"])
        if ref is None or x["digest_value"] != perf.value_digest(srows, x["workload"], x["scale"], ref):
            continue
        x.update(status="ok", equivalent="value",
                 note="%s with %s" % (rdfcompare.VALUE_EQUAL, ref["engine"]))
        changed += 1
        print("%s %s %s: value" % (x["workload"], x["scale"], x["engine"]))
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print("%d rows judged equal by value" % changed)


if __name__ == "__main__":
    main()
