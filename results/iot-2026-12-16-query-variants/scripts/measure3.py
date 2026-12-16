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



VAR = re.compile(r'\?([A-Za-z_][A-Za-z0-9_]*)')


def sub_vars(text, f):
    """Apply f to each variable token of text outside string literals."""
    out, j, n = [], 0, len(text)
    while j < n:
        ch = text[j]
        if ch == '"':
            k = j + 1
            while text[k] != '"':
                k += 2 if text[k] == '\\' else 1
            out.append(text[j:k + 1]); j = k + 1
        elif ch == '?' and j + 1 < n and (text[j + 1].isalnum() or text[j + 1] == '_'):
            m = VAR.match(text, j)
            out.append(f(m.group(1))); j = m.end()
        else:
            out.append(ch); j += 1
    return "".join(out)


def parse_binds(w):
    """[(expr, var)] if w holds only BINDs, else None."""
    binds, j = [], 0
    while True:
        while j < len(w) and w[j].isspace():
            j += 1
        if j >= len(w):
            return binds
        if not w.startswith("BIND(", j):
            return None
        e = match_close(w, j + 4, "(", ")")
        inner = w[j + 5:e]
        a = inner.rindex(" AS ?")
        binds.append((inner[:a].strip(), inner[a + 5:].strip()))
        j = e + 1


def inline_terms(q):
    """In every sub-query whose WHERE holds only BINDs, put the terms in the template:
    a constant or a variable as is, any other expression as ?{expr}; the WHERE is emptied."""
    starts = [m.start() for m in re.finditer(r"GENERATE \{", q)][1:]
    n = 0
    for g in reversed(starts):
        if q.startswith("FROM ", g - 5):
            continue
        t0 = g + len("GENERATE ")
        t1 = match_close(q, t0, "{", "}")
        rest = q[t1 + 1:]
        k = 0
        while rest[k].isspace():
            k += 1
        if rest.startswith("FROM GENERATE {", k):
            e = match_close(rest, k + len("FROM GENERATE "), "{", "}")
            k = rest.index(".", e) + 1
        w0 = rest.find("WHERE {", k)
        if w0 < 0 or "GENERATE {" in rest[k:w0] or "}" in rest[k:w0]:
            continue
        w1 = match_close(rest, w0 + 6, "{", "}")
        binds = parse_binds(rest[w0 + 7:w1])
        if not binds:
            continue
        val = {}
        for expr, v in binds:
            expr = sub_vars(expr, lambda x: val[x] if x in val else "?" + x)
            if re.fullmatch(r"<[^>]*>|\?[A-Za-z0-9_]+", expr):
                val[v] = expr
            else:
                val[v] = "(" + expr + ")"
        def term(x):
            if x not in val:
                return "?" + x
            e = val[x]
            return e if not e.startswith("(") else "?{" + e[1:-1] + "}"
        tmpl = sub_vars(q[t0 + 1:t1], term)
        a = t1 + 1
        q = q[:t0 + 1] + tmpl + q[t1:a + w0] + "WHERE { }" + q[a + w1 + 1:]
        n += 1
    return q, n


def no_batch(q):
    return re.subn(r"(iter:CSV\(<[^>]+>), 10000, ", r"\1, ", q)


def variant(q, name):
    if name == "terms in template":
        return inline_terms(q)
    if name == "no batch size":
        return no_batch(q)
    if name == "all five":
        q, a = simplify(q); q, b = drop_headers(q); q, c = one_key_graph(q)
        q, d = inline_terms(q); q, e = no_batch(q)
        return q, (a, b, c, d, e)
    raise ValueError(name)

VARIANTS = ["terms in template", "no batch size", "all five"]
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
        json.dump(results, open(os.path.join(OUT, "results3.json"), "w"), indent=1)
print(json.dumps(results), flush=True)
