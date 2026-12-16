import csv, io, subprocess, sys
T = "/mnt/nvme0/dev/github.com/sparql-generate/kgc-bench/build/third_party-2026-12-16"
pins = {}
for l in open("/mnt/nvme0/dev/github.com/sparql-generate/kgc-bench/versions.env"):
    if "=" in l and not l.startswith("#"):
        k, v = l.strip().split("=", 1); pins[k] = v
for repo, key in [("rml-core","RML_CORE_COMMIT"),("rml-io","RML_IO_COMMIT"),("rml-fnml","RML_FNML_COMMIT"),("rml-cc","RML_CC_COMMIT"),("rml-star","RML_STAR_COMMIT"),("rml-lv","RML_LV_COMMIT")]:
    g = lambda *a: subprocess.run(["git","-C",f"{T}/{repo}",*a],capture_output=True,text=True).stdout
    old = pins[key]
    def meta(rev):
        rows = list(csv.DictReader(io.StringIO(g("show", f"{rev}:test-cases/metadata.csv"))))
        return {r["ID"]: r for r in rows}
    a, b = meta(old), meta("HEAD")
    changed_files = {}
    for line in g("diff","--name-status",old,"HEAD","--","test-cases").splitlines():
        st, path = line.split("\t",1)
        parts = path.split("/")
        if len(parts) >= 3:
            changed_files.setdefault(parts[1], []).append(f"{st}:{parts[2]}")
    print(f"== {repo} {old[:7]}..{g('rev-parse','--short','HEAD').strip()}: {len(a)} -> {len(b)} cases")
    for c in sorted(set(b)-set(a)): print("  NEW    ", c, "error=" + b[c].get("error",""), changed_files.get(c))
    for c in sorted(set(a)-set(b)): print("  REMOVED", c)
    for c in sorted(set(a)&set(b)):
        diffs = [k for k in b[c] if k not in ("spec","specification") and a[c].get(k) != b[c].get(k)]
        diffs += [k for k in a[c] if k not in b[c]]
        if diffs or c in changed_files:
            print("  CHANGED", c, {k:(a[c].get(k),b[c].get(k)) for k in diffs if k not in ("title","description")}, "text:" + ",".join(k for k in diffs if k in ("title","description")), changed_files.get(c))
    others = [k for k in changed_files if k not in a and k not in b]
    if others: print("  dirs not in metadata:", others)
    print("  columns", list(next(iter(a.values())).keys()) == list(next(iter(b.values())).keys()))
