"""GTFS scale 10: time of the translated query, of the same query with each IRI-safe
expression IF(REGEX(STR(x), ascii), ENCODE_FOR_URI(STR(x)), REPLACE(...)) replaced by
ENCODE_FOR_URI(STR(x)), and of the hand-written query; pysparql-generate and the Java engine,
3 cold runs each. Run from kgc-bench/, inside pilotage/bin/capped.sh."""
import json, os, re, shutil, statistics, sys
sys.path.insert(0, os.getcwd())
from harness import engines, perf, workloads

OUT = sys.argv[1]
SCALE = int(sys.argv[2]) if len(sys.argv) > 2 else 10
RUNS = int(os.environ.get("RUNS", "5"))


def match_paren(s, i):
    """Index of the ')' that closes the '(' at s[i], skipping string literals."""
    depth, j, n = 0, i, len(s)
    while j < n:
        c = s[j]
        if c == '"':
            j += 1
            while s[j] != '"':
                j += 2 if s[j] == '\\' else 1
        elif c == '(':
            depth += 1
        elif c == ')':
            depth -= 1
            if depth == 0:
                return j
        j += 1
    raise ValueError("unbalanced")


def simplify(q):
    out, i, n = [], 0, 0
    while True:
        k = q.find("IF(REGEX(STR(", i)
        if k < 0:
            out.append(q[i:])
            break
        end = match_paren(q, k + 2)               # the IF( ... )
        a = k + len("IF(REGEX(STR(")
        x = q[a:match_paren(q, a - 1)]            # the argument of STR(
        if not q.startswith('IF(REGEX(STR(%s), "^[\\\\x00-\\\\x7F]*$")' % x, k):
            out.append(q[i:k + 3])                # another test (absolute IRI): kept
            i = k + 3
            continue
        out.append(q[i:k])
        out.append("ENCODE_FOR_URI(STR(%s))" % x)
        i, n = end + 1, n + 1
    return "".join(out), n


def lines(p):
    with open(p, "rb") as f:
        return set(f.read().splitlines())


wl = workloads.ALL["gtfs"]
cases = [("pysg", engines.PySGTranslated()), ("sg", engines.SGJava("sg-java-translated", "sg-java", translated=True)),
         ("pysg", engines.PySG()), ("sg", engines.SGJava())]
results, outputs = [], {}
for fam, eng in cases:
    work = os.path.join(OUT, eng.name)
    shutil.rmtree(work, ignore_errors=True)
    job = wl.job(SCALE, work)
    eng.prepare(job, work, "18g")
    variants = [("translated" if eng.lang == "rml" else "hand-written", work)]
    if eng.lang == "rml":
        w2 = work + "-simplified"
        shutil.rmtree(w2, ignore_errors=True)
        shutil.copytree(work, w2, symlinks=True)
        q, n = simplify(open(os.path.join(work, "query.rqg")).read())
        open(os.path.join(w2, "query.rqg"), "w").write(q)
        print("simplified", n, "IRI-safe expressions", flush=True)
        variants.append(("translated, ENCODE_FOR_URI only", w2))
    for label, w in variants:
        times = []
        for r in range(RUNS):
            o = os.path.join(w, "out.nt")
            if os.path.exists(o):
                os.remove(o)
            cmd = eng.command(job, w, "18g")
            st, wall, rss, err, _ = perf.timed(cmd, 600, cwd=w, env=perf.engine_env(eng))
            print(fam, label, r, st, wall, rss, err[-200:] if st != "ok" else "", flush=True)
            times.append(wall)
        outputs[(fam, label)] = lines(os.path.join(w, "out.nt"))
        results.append({"engine": fam, "query": label, "median_s": round(statistics.median(times), 2),
                        "runs_s": [round(t, 2) for t in times], "triples": len(outputs[(fam, label)])})
for fam in ("pysg", "sg"):
    a, b = outputs[(fam, "translated")], outputs[(fam, "translated, ENCODE_FOR_URI only")]
    print(fam, "same output:", a == b, "only in translated:", len(a - b), "only in simplified:", len(b - a))
print(json.dumps(results, indent=1))
json.dump(results, open(os.path.join(OUT, "results.json"), "w"), indent=1)
