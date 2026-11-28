"""The oracle: RDF dataset isomorphism, named graphs included.

Two outputs are equivalent when they have the same set of non-empty named
graphs (the default graph counting as one) and pairwise isomorphic graphs.
Outputs are never compared as text. Adapted from the kgc-study harness
(runner.py) of the same author.
"""

import os
import subprocess

import hashlib
import re
import shutil
import tempfile

import rdflib
from rdflib import BNode, Dataset, Graph, Literal, URIRef
from rdflib.namespace import XSD
from rdflib.compare import isomorphic, to_isomorphic, graph_diff

# Literals as written: rdflib otherwise respells a valid lexical form canonically when it
# parses it ("0"^^xsd:boolean read as "false"), so that equality by value would pass
# unreported; the judge compares as written, then by value (equal_by_value).
rdflib.NORMALIZE_LITERALS = False

FORMATS = {".nq": "nquads", ".nt": "nquads", ".ttl": "turtle",
           ".trig": "trig", ".n3": "n3", ".rdf": "xml", ".rdfxml": "xml",
           ".jsonld": "json-ld", ".rdfjson": "rdf-json"}

# compressed outputs (RML-IO targets): extension -> how to read the one file inside
COMPRESSIONS = (".gz", ".zip", ".tar.xz", ".tar.gz")

# RDF-star: a quoted triple << s p o >> becomes a blank node b with the three
# triples b STAR_S s, b STAR_P p, b STAR_O o (one blank node per distinct
# quoted triple of a document), so that RDF-star isomorphism is checked as
# plain RDF isomorphism. Every side is encoded alike.
STAR = "https://w3id.org/kgc-bench/rdf-star#"
STAR_S, STAR_P, STAR_O = (URIRef(STAR + x) for x in ("subject", "predicate", "object"))


def load_dataset(path, fmt=None):
    """Parse an RDF file into a Dataset. N-Triples is read as N-Quads (it is
    a subset), so that every engine's output goes through the same parser.

    Two normalisations, applied to every side alike: a literal typed
    xsd:string is the simple literal (RDF 1.1); and when an N-Quads file
    holds IRIs with spaces (rml:UnsafeIRI, RML-Core 0027b), which the parser
    rejects, the spaces are written %20 before parsing."""
    ds = Dataset(default_union=False)
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        return ds
    for ext in COMPRESSIONS:
        if path.endswith(ext) and not fmt:
            with tempfile.TemporaryDirectory(prefix="kgcb-unpack-") as d:
                inner = decompress(path, d)
                return load_dataset(inner, None) if inner else ds
    if encoding(path) == "utf-16":
        # an RML-IO target in UTF-16 (rml:encoding rml:UTF-16): read as UTF-8
        with tempfile.TemporaryDirectory(prefix="kgcb-utf16-") as d:
            inner = os.path.join(d, os.path.basename(path))
            with open(path, encoding="utf-16") as src, open(inner, "w", encoding="utf-8") as dst:
                dst.write(src.read())
            return load_dataset(inner, fmt)
    fmt = fmt or FORMATS.get(os.path.splitext(path)[1], "nquads")
    if fmt == "rdf-json":
        return _normalise(_load_rdf_json(path))
    if fmt == "nquads" and _is_star(path):
        return _normalise(_load_star(path))
    if fmt in ("nquads", "trig"):
        try:
            ds.parse(path, format=fmt)
        except Exception:
            if fmt != "nquads":
                raise
            ds = Dataset(default_union=False)
            text = open(path, encoding="utf-8").read()
            text = re.sub(r"<[^<>\"\n]*>", lambda m: m.group(0).replace(" ", "%20"), text)
            with tempfile.NamedTemporaryFile("w", suffix=".nq", delete=False,
                                             encoding="utf-8") as f:
                f.write(text)
            ds.parse(f.name, format=fmt)
            os.unlink(f.name)
    else:
        g = Graph()
        g.parse(path, format=fmt)
        for t in g:
            ds.default_context.add(t)
    return _normalise(ds)


def encoding(path):
    """'utf-16' for a file that starts with a UTF-16 byte order mark, else
    'utf-8'."""
    with open(path, "rb") as f:
        return "utf-16" if f.read(2) in (b"\xff\xfe", b"\xfe\xff") else "utf-8"


def decompress(path, into):
    """The file inside a compressed output (gzip, zip, tar.xz, tar.gz),
    extracted into the directory into, named after the archive without its
    compression extension (a member's own name for zip and tar); None when
    the archive holds no file."""
    import gzip
    import tarfile
    import zipfile
    if path.endswith((".tar.xz", ".tar.gz")):
        with tarfile.open(path) as t:
            members = [m for m in t.getmembers() if m.isfile()]
            if not members:
                return None
            out = os.path.join(into, os.path.basename(members[0].name))
            with t.extractfile(members[0]) as src, open(out, "wb") as dst:
                shutil.copyfileobj(src, dst)
            return out
    if path.endswith(".zip"):
        with zipfile.ZipFile(path) as z:
            names = [n for n in z.namelist() if not n.endswith("/")]
            if not names:
                return None
            out = os.path.join(into, os.path.basename(names[0]))
            with z.open(names[0]) as src, open(out, "wb") as dst:
                shutil.copyfileobj(src, dst)
            return out
    out = os.path.join(into, os.path.basename(path)[:-len(".gz")])
    with gzip.open(path, "rb") as src, open(out, "wb") as dst:
        shutil.copyfileobj(src, dst)
    return out


def _load_rdf_json(path):
    """RDF 1.1 JSON Alternate Serialization (RDF/JSON), which rdflib does not
    read: {subject: {predicate: [{type, value, lang?, datatype?}]}}."""
    import json
    ds = Dataset(default_union=False)

    def term(v):
        if v.startswith("_:"):
            return BNode(v[2:])
        return URIRef(v)
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    for s, preds in doc.items():
        for p, objs in preds.items():
            for o in objs:
                if o["type"] == "literal":
                    obj = Literal(o["value"], lang=o.get("lang"),
                                  datatype=URIRef(o["datatype"]) if o.get("datatype") else None)
                elif o["type"] == "bnode":
                    obj = BNode(o["value"][2:] if o["value"].startswith("_:") else o["value"])
                else:
                    obj = URIRef(o["value"])
                ds.default_context.add((term(s), URIRef(p), obj))
    return ds


def _is_star(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return any("<<" in line for line in f)


def _load_star(path):
    """N-Triples-star / N-Quads-star, read with pyoxigraph (rdflib has no
    RDF-star parser), each quoted triple encoded as a blank node (STAR)."""
    import pyoxigraph as ox
    ds = Dataset(default_union=False)
    quoted = {}       # (graph name, quoted triple) -> blank node
    extra = []
    graph = [None]    # the graph of the quad being read

    def term(t):
        if isinstance(t, ox.Triple):
            key = (graph[0], term(t.subject), term(t.predicate), term(t.object))
            if key not in quoted:
                b = quoted[key] = BNode("q%d" % len(quoted))
                extra.extend([(b, STAR_S, key[1]), (b, STAR_P, key[2]), (b, STAR_O, key[3])])
            return quoted[key]
        if isinstance(t, ox.NamedNode):
            return URIRef(t.value)
        if isinstance(t, ox.BlankNode):
            return BNode("b" + t.value)
        if isinstance(t, ox.Literal):
            dt = t.datatype.value if t.datatype else None
            if t.language:
                return Literal(t.value, lang=t.language)
            return Literal(t.value, datatype=URIRef(dt) if dt and not dt.endswith(
                "#string") else None)
        return None  # the default graph
    # RDF 1.2 triple terms <<( s p o )>> (Jena 5, SPARQL-Generate) are read as the
    # RDF-star quoted triples << s p o >> of the expected outputs (pyoxigraph 0.3)
    text = open(path, encoding="utf-8").read().replace("<<(", "<<").replace(")>>", ">>")
    import io
    with io.BytesIO(text.encode("utf-8")) as f:
        for q in ox.parse(f, "application/n-quads"):
            g = getattr(q, "graph_name", None)
            gname = None if g is None or isinstance(g, ox.DefaultGraph) else term(g)
            graph[0] = gname
            target = ds.default_context if gname is None else ds.graph(gname)
            target.add((term(q.subject), term(q.predicate), term(q.object)))
            for t in extra:
                target.add(t)
            extra.clear()
    return ds


def _normalise(ds):
    """The two normalisations of load_dataset on a parsed dataset: xsd:string
    literals as simple literals, and the spaces of an IRI as %20, whether the
    file wrote them raw (re-read with %20 by load_dataset) or escaped
    (\\u0020, which the parser decodes: the N-Quads writer of Jena)."""
    def n(t):
        if isinstance(t, Literal) and t.datatype == XSD.string:
            return Literal(str(t))
        if isinstance(t, URIRef) and " " in t:
            return URIRef(str(t).replace(" ", "%20"))
        return t
    if not any((isinstance(o, Literal) and o.datatype == XSD.string)
               or any(isinstance(x, URIRef) and " " in x for x in (s, p, o))
               for s, p, o, _ in ds.quads((None, None, None, None))):
        return ds
    out = Dataset(default_union=False)
    default = ds.default_context.identifier
    for s, p, o, g in ds.quads((None, None, None, None)):
        gid = g.identifier if hasattr(g, "identifier") else g
        target = out.default_context if gid is None or gid == default else out.graph(n(gid))
        target.add((n(s), n(p), n(o)))
    return out


# Equality by value (Maxime, 2026-11-28): the judge is strict on the definition of a
# datatype rather than on the lexical forms of the expected outputs. A literal of one of
# these XSD datatypes whose lexical form is valid for it is replaced by one canonical
# spelling of its value, on both sides, before a second comparison: "3.4916E4" and
# "34916" as xsd:double, "0" and "false" as xsd:boolean, "01" and "1" as xsd:integer.
# A lexical form that the datatype refuses is left as it is, so it still differs: a
# fault. A case that passes only so is reported (VALUE_EQUAL).
VALUE_EQUAL = "value equality"
_XSD = "http://www.w3.org/2001/XMLSchema#"
_INTEGER_TYPES = {  # name: (min, max), None for no bound
    "integer": (None, None), "nonNegativeInteger": (0, None), "positiveInteger": (1, None),
    "nonPositiveInteger": (None, 0), "negativeInteger": (None, -1),
    "long": (-2**63, 2**63 - 1), "int": (-2**31, 2**31 - 1), "short": (-2**15, 2**15 - 1),
    "byte": (-128, 127), "unsignedLong": (0, 2**64 - 1), "unsignedInt": (0, 2**32 - 1),
    "unsignedShort": (0, 2**16 - 1), "unsignedByte": (0, 255)}
_RE_INT = re.compile(r"^[+-]?[0-9]+$")
_RE_DEC = re.compile(r"^[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)$")
_RE_DBL = re.compile(r"^([+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]+)?|[+-]?INF|NaN)$")


def canonical_value(lexical, datatype):
    """One spelling of the value of a literal of a numeric or boolean XSD datatype, or
    None when the datatype is not one of them or the lexical form is not valid for it
    (XML Schema 1.1 Part 2 lexical spaces; leading and trailing spaces are not
    collapsed: whiteSpace facet aside, an RML output writes the form it computes)."""
    if not datatype or not str(datatype).startswith(_XSD):
        return None
    t, v = str(datatype)[len(_XSD):], lexical
    if t == "boolean":
        return {"true": "true", "1": "true", "false": "false", "0": "false"}.get(v)
    if t in _INTEGER_TYPES:
        if not _RE_INT.match(v):
            return None
        n = int(v)
        lo, hi = _INTEGER_TYPES[t]
        if (lo is not None and n < lo) or (hi is not None and n > hi):
            return None
        return str(n)
    if t == "decimal":
        if not _RE_DEC.match(v):
            return None
        from decimal import Decimal
        d = Decimal(v).normalize()
        return "0" if d == 0 else format(d, "f")
    if t in ("double", "float"):
        if not _RE_DBL.match(v):
            return None
        if v.lstrip("+") == "INF":
            return "INF"
        if v in ("-INF", "NaN"):
            return v
        x = float(v)
        if t == "float":
            import struct
            x = struct.unpack("f", struct.pack("f", x))[0] if abs(x) < 3.5e38 else x
            return "%.9g" % x if x == x and abs(x) != float("inf") else ("INF" if x > 0 else "-INF")
        return repr(x) if abs(x) != float("inf") else ("INF" if x > 0 else "-INF")
    return None


def value_normalise(ds):
    """(dataset, n): ds with every valid numeric or boolean literal in its canonical
    spelling (canonical_value), and the number of literals respelled."""
    count = [0]

    def n(t):
        if isinstance(t, Literal) and t.datatype is not None:
            c = canonical_value(str(t), t.datatype)
            if c is not None and c != str(t):
                count[0] += 1
                return Literal(c, datatype=t.datatype)
        return t
    out = Dataset(default_union=False)
    default = ds.default_context.identifier
    for s, p, o, g in ds.quads((None, None, None, None)):
        gid = g.identifier if hasattr(g, "identifier") else g
        target = out.default_context if gid is None or gid == default else out.graph(gid)
        target.add((s, p, n(o)))
    return out, count[0]


def equal_by_value(a, b):
    """(True, n) when two datasets that are not isomorphic are once their numeric and
    boolean literals are spelled canonically (n literals respelled on both sides)."""
    na, ca = value_normalise(a)
    nb, cb = value_normalise(b)
    ok, _ = datasets_isomorphic(na, nb)
    return ok, ca + cb


# Skolem IRIs of earlier versions of rml2sparql-generate
GENID = "https://w3id.org/sparql-generate/.well-known/genid/"


def deskolemize(ds, prefix=GENID):
    """delta: every IRI with the Skolem prefix becomes a blank node,
    injectively (one blank node per IRI)."""
    def d(t):
        if isinstance(t, URIRef) and str(t).startswith(prefix):
            return BNode("sk" + hashlib.md5(str(t).encode()).hexdigest())
        return t
    out = Dataset(default_union=False)
    default = ds.default_context.identifier
    for s, p, o, g in ds.quads((None, None, None, None)):
        gid = g.identifier if hasattr(g, "identifier") else g
        q = (d(s), p, d(o))
        if gid is None or gid == default:
            out.default_context.add(q)
        else:
            out.graph(gid).add(q)
    return out


def graphs_by_name(ds):
    """{graph name (None for the default graph): Graph} — non-empty graphs."""
    out = {}
    default = ds.default_context.identifier
    for ctx in ds.contexts():
        g = Graph()
        for t in ctx:
            g.add(t)
        if len(g) == 0:
            continue
        out[None if ctx.identifier == default else ctx.identifier] = g
    return out


def _has_bnodes(g):
    return any(isinstance(t, BNode) for tr in g for t in tr)


def datasets_isomorphic(a, b):
    """(True, '') or (False, a short explanation of the first difference).
    Graphs without blank nodes are compared as sets of triples: rdflib's
    canonicalisation (isomorphic, to_isomorphic) of a large graph takes tens
    of gigabytes."""
    ga, gb = graphs_by_name(a), graphs_by_name(b)
    if set(ga) != set(gb):
        return False, "different named graphs: got %s, expected %s" % (
            sorted(map(str, ga)), sorted(map(str, gb)))
    for name in ga:
        if not _has_bnodes(ga[name]) and not _has_bnodes(gb[name]):
            sa, sb = set(ga[name]), set(gb[name])
            if sa != sb:
                ex_a = min(sa - sb, default=None)
                ex_b = min(sb - sa, default=None)
                return False, "graph %s differs (%d vs %d triples, %d and %d apart); extra: %s; missing: %s" % (
                    name or "(default)", len(sa), len(sb), len(sa - sb), len(sb - sa),
                    _short(ex_a), _short(ex_b))
            continue
        if not isomorphic(ga[name], gb[name]):
            _, only_a, only_b = graph_diff(to_isomorphic(ga[name]),
                                           to_isomorphic(gb[name]))
            ex_a = next(iter(sorted(only_a.triples((None, None, None)))), None)
            ex_b = next(iter(sorted(only_b.triples((None, None, None)))), None)
            return False, "graph %s differs (%d vs %d triples); extra: %s; missing: %s" % (
                name or "(default)", len(ga[name]), len(gb[name]),
                _short(ex_a), _short(ex_b))
    return True, ""


def _short(t):
    if t is None:
        return "-"
    return " ".join(x.n3() for x in t)[:160]


def count_quads(path):
    """Number of distinct non-blank lines of an N-Triples/N-Quads file: the
    triple count used at scales too large for an in-memory isomorphism check
    (each engine serialises a given term always the same way)."""
    if not path or not os.path.exists(path):
        return None
    return count_distinct_lines(path, "grep -v '^[[:space:]]*$' %s | grep -v '^#'" % _q(path))


def count_distinct_lines(path, producer):
    """Distinct lines printed by the shell pipeline producer, sorted with a
    bounded buffer (1G, spilling next to the file) in a memory-capped scope."""
    from harness import sandbox
    tmp = os.path.dirname(os.path.abspath(path))
    # the spill files are compressed (zstd, when installed): uncompressed, they are as
    # large as the output itself
    import shutil
    zst = " --compress-program=zstd" if shutil.which("zstd") else ""
    cmd = "%s | sort -u -S 2G -T %s --parallel=4%s | wc -l" % (producer, _q(tmp), zst)
    r = sandbox.run(["sh", "-c", cmd], None, env=dict(os.environ, LC_ALL="C"))
    if r["status"] != "ok":
        raise RuntimeError("counting the triples of %s: %s %s" % (path, r["status"],
                                                                 r["stderr"][-200:]))
    return int(r["stdout"].strip() or 0)


def _q(p):
    return "'" + p.replace("'", "'\\''") + "'"


def riot():
    """Jena's riot (engines/apache-jena-<JENA_VERSION>): parses and writes RDF in a stream."""
    from harness import ENGINES, VERSIONS
    return os.path.join(ENGINES, "apache-jena-%s" % VERSIONS.get("JENA_VERSION", ""), "bin", "riot")


# riot writes C0 control characters raw; canonical N-Quads (RDFC-1.0, section 4.3) writes
# \b, and \uXXXX for the others but \t \n \f \r, which riot escapes the same way
_CANON_CTL = (r"perl -pe 's/\x08/\\b/g; "
              r"s/([\x00-\x07\x0B\x0E-\x1F\x7F])/sprintf(q(\\u%04X), ord $1)/ge'")
VALUE_LEXICAL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                             "scripts", "digest", "value_lexical.pl")
# the fingerprint of an output without blank nodes: no limit before (None), a bound now
# that a stage waits for the value fingerprint (a day: GTFS scale 1000 is tens of GB)
DIGEST_TIMEOUT_S = 86400
RDFC_TIMEOUT_S = 600   # the canonicalization of an output with blank nodes (in memory)


def rdfc_command():
    """The RDFC-1.0 canonicalizer: scripts/rdfc/rdfc.js on rdf-canonize, Node.js pinned."""
    from harness import ENGINES, ROOT, VERSIONS
    node = os.path.join(ENGINES, "node-v%s-linux-x64" % VERSIONS["NODE_VERSION"], "bin", "node")
    pkg = os.path.join(ENGINES, "rdfc-%s" % VERSIONS["RDF_CANONIZE_VERSION"], "node_modules",
                       "rdf-canonize")
    return node, os.path.join(ROOT, "scripts", "rdfc", "rdfc.js"), pkg


def digest(path, fmt="nt", rdfc_timeout=None, mem_cap=None):
    """The fingerprint of an output, computed without loading it when it has no
    blank node: the file rewritten in canonical N-Quads (riot, then the escapes of
    RDFC-1.0: one spelling per term), its lines sorted and deduplicated (sort -u,
    bounded buffer, compressed spills next to the file), then their SHA-256 and their
    number. With blank nodes, the deduplicated quads go through RDFC-1.0 (W3C RDF
    Dataset Canonicalization, rdf-canonize; in memory, under the memory cap and
    rdfc_timeout), which labels them canonically, and the canonical quads are sorted
    and hashed the same way: both fingerprints compare. Returns {"sha256" ("" when
    RDFC-1.0 did not finish), "quads" (distinct), "bnodes", "reason"}. fmt: "nt"
    (N-Triples or N-Quads) or "turtle". Raises RuntimeError when riot cannot parse
    the file."""
    first = _digest(path, fmt, None)
    first.update(bnodes=first.pop("flag"), reason="")
    if not first["bnodes"]:
        return first
    # the value fingerprint of a dataset with blank nodes would need RDFC-1.0 again
    first["sha256_value"] = ""
    try:
        second = _digest(path, fmt, rdfc_timeout or RDFC_TIMEOUT_S, mem_cap)
        first.update(sha256=second["sha256"], quads=second["quads"])
    except RuntimeError as e:
        first.update(sha256="", reason="RDFC-1.0: %s" % str(e)[-200:])
    return first


def _digest(path, fmt, rdfc_timeout, mem_cap=None):
    from harness import java, sandbox
    if not os.path.exists(riot()):
        raise RuntimeError("Jena riot not installed (%s): run scripts/fetch_engines.sh"
                           % os.path.basename(os.path.dirname(os.path.dirname(riot()))))
    import shutil
    import tempfile
    tmp = os.path.dirname(os.path.abspath(path))
    zst = " --compress-program=zstd" if shutil.which("zstd") else ""
    fd, counts = tempfile.mkstemp(prefix="kgcb-digest-", suffix=".txt", dir=tmp)
    os.close(fd)
    syntax = "turtle" if fmt == "turtle" else "nquads"
    sort = " | sort -u -S 2G -T %s --parallel=4%s" % (_q(tmp), zst)
    canon = ""
    if rdfc_timeout:
        from harness import perf
        node, script, pkg = rdfc_command()
        heap = perf.default_xmx()[:-1]   # 75 % of the memory limit, in MB
        canon = sort + " | %s --max-old-space-size=%s %s %s" % (_q(node), heap, _q(script), _q(pkg))
    # the value fingerprint (sha256_value), in the same pass: the canonical N-Quads also
    # go through scripts/digest/value_lexical.pl (numeric and boolean literals respelled
    # by value), sorted and hashed apart; not for the RDFC-1.0 pass
    vfile = counts + ".value"
    value = "" if rdfc_timeout else " | tee >(perl %s%s | sha256sum > %s)" % (
        _q(VALUE_LEXICAL), sort, _q(vfile))
    cmd = ("set -o pipefail; %s --nocheck --syntax=%s --output=nquads %s | %s%s%s%s"
           " | awk -v f=%s '{print} /_:/ {b=1} END {print NR, b + 0 > f}' | sha256sum%s") % (
        _q(riot()), syntax, _q(path), _CANON_CTL, value, canon, sort, _q(counts),
        "" if rdfc_timeout else "; s=$?; until [ -s %s ]; do sleep 0.1; done; exit $s" % _q(vfile))
    env = dict(os.environ, LC_ALL="C", JVM_ARGS="-Xmx2g",
               JAVA_HOME=os.path.dirname(os.path.dirname(java())))
    sha_value = ""
    try:
        r = sandbox.run(["bash", "-c", cmd], rdfc_timeout or DIGEST_TIMEOUT_S, env=env,
                        mem_cap=mem_cap)
        n = open(counts).read().split()
        if os.path.exists(vfile):
            sha_value = (open(vfile).read().split() or [""])[0]
    except OSError:
        n = []
    finally:
        for f in (counts, vfile):
            if os.path.exists(f):
                os.remove(f)
    if r["status"] != "ok" or len(n) != 2:
        raise RuntimeError("%s of %s: %s" % ("canonicalization" if rdfc_timeout else "digest",
                                             path, r["status"] + " " + r["stderr"][-300:]))
    return {"sha256": r["stdout"].split()[0], "quads": int(n[0]), "flag": n[1] == "1",
            "sha256_value": sha_value}
