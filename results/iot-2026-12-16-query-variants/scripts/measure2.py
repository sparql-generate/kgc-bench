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



def match_close(s, i, o, c):
    """Index of the closing c of the o at s[i], skipping string literals."""
    depth, j = 0, i
    while True:
        ch = s[j]
        if ch == '"':
            j += 1
            while s[j] != '"':
                j += 2 if s[j] == '\\' else 1
        elif ch == o:
            depth += 1
        elif ch == c:
            depth -= 1
            if depth == 0:
                return j
        j += 1


def drop_headers(q):
    """Remove the sub-queries that check the header of a CSV file (iter:CSVHeaders)."""
    n = 0
    while True:
        k = q.find("GENERATE { } ITERATOR iter:CSVHeaders(")
        if k < 0:
            return q, n
        h = q.find("HAVING (", k)
        e = match_close(q, h + 7, "(", ")")
        dot = q.index(".", e)
        q, n = q[:k] + q[dot + 1:], n + 1


def one_key_graph(q):
    """Move the FROM GENERATE of every join sub-query into one FROM GENERATE of the
    outermost query (the keys have one predicate per join)."""
    inner, n = [], 0
    while True:
        k = q.find("FROM GENERATE {")
        if k < 0:
            break
        b = k + len("FROM GENERATE ")
        e = match_close(q, b, "{", "}")
        inner.append(q[b + 1:e])
        dot = q.index(".", e)
        q, n = q[:k] + q[dot + 1:], n + 1
    g = q.index("GENERATE {")
    e = match_close(q, g + len("GENERATE "), "{", "}")
    q = q[:e + 1] + "\nFROM GENERATE {\n" + "\n".join(inner) + "\n} .\n" + q[e + 1:]
    return q, n


def variant(q, name):
    if name == "no header checks":
        return drop_headers(q)
    if name == "one key graph":
        return one_key_graph(q)
    if name == "all three":
        q, a = simplify(q); q, b = drop_headers(q); q, c = one_key_graph(q)
        return q, (a, b, c)
    raise ValueError(name)


VARIANTS = ["no header checks", "one key graph", "all three"]
wl = workloads.ALL["gtfs"]
cases = [("pysg", engines.PySGTranslated()), ("sg", engines.SGJava("sg-java-translated", "sg-java", translated=True))]
results = []
for fam, eng in cases:
    work = os.path.join(OUT, eng.name)
    shutil.rmtree(work, ignore_errors=True)
    job = wl.job(SCALE, work)
    eng.prepare(job, work, "18g")
    variants = [("translated", work)]
    for v in VARIANTS:
        w2 = work + "-" + v.replace(" ", "-")
        shutil.rmtree(w2, ignore_errors=True)
        shutil.copytree(work, w2, symlinks=True)
        q, n = variant(open(os.path.join(work, "query.rqg")).read(), v)
        open(os.path.join(w2, "query.rqg"), "w").write(q)
        print(fam, v, "changes:", n, flush=True)
        variants.append((v, w2))
    for label, w in variants:
        times = []
        for r in range(RUNS):
            o = os.path.join(w, "out.nt")
            if os.path.exists(o):
                os.remove(o)
            cmd = eng.command(job, w, "18g")
            st, wall, rss, err, _ = perf.timed(cmd, 600, cwd=w, env=perf.engine_env(eng))
            print(fam, label, r, st, wall, rss, err[-300:] if st != "ok" else "", flush=True)
            times.append(wall)
        results.append({"engine": fam, "query": label, "median_s": round(statistics.median(times), 2),
                        "runs_s": [round(t, 2) for t in times]})
        json.dump(results, open(os.path.join(OUT, "results2.json"), "w"), indent=1)
print(json.dumps(results), flush=True)
