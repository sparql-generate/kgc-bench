"""The datatype-aware canonical forms of the benchmark, in one place: the conformance judge
(harness.rdfcompare.equal_by_value) and the fingerprints of the performance runs
(harness.rdfcompare.digest) both use them, so that they agree.

As a filter of canonical N-Quads (stdin to stdout), applied before a fingerprint:

- `--literals`: every literal of a numeric or boolean XSD datatype whose lexical form is
  valid for its datatype is respelled in its canonical form; a lexical form the datatype
  refuses is left as it is, so it still differs (a fault). This is the equality by value of
  the judge (Maxime, 2026-11-28: strict on the definition of the datatype rather than on the
  lexical forms of the expected outputs): "3.4916E4" and "34916" as xsd:double, "0" and
  "false" as xsd:boolean, "01" and "1" as xsd:integer. RML-Core's natural RDF lexical form
  is the one on which implementations SHOULD apply the XSD canonical mapping;
- without option (the workloads that ask for it, GTFS France: real data, whose identifiers
  have non-ASCII characters and whose numbers are written in several ways), the literals as
  above and, in an IRI, a sequence of percent-encoded octets that is the UTF-8 encoding of a
  non-ASCII character replaced by that character: RML-Core builds an IRI from a template
  with the IRI-safe version of each value, which keeps such characters ("Zoë Krüger" gives
  "Zoë%20Krüger", RML-Core, IRI encoding); an engine that writes their URI-safe version
  ("Zo%C3%AB%20Kr%C3%BCger") gives the same IRI after this filter. An encoded ASCII
  character (%3A) is kept: a ':' written as is gives another IRI.

Lexical spaces and canonical mappings: XML Schema 1.1 Part 2. A lexical form is taken as
written: RDF applies no whitespace processing to it, so " 1" is no xsd:integer.

Usage: ... | python3 -I harness/ntnormalise.py [--literals] | ...
"""
import decimal
import re
import struct
import sys

XSD = "http://www.w3.org/2001/XMLSchema#"
IRI = re.compile(r"<[^<>\s]*>")
UTF8 = re.compile(r"(?:%[C-Fc-f][0-9A-Fa-f](?:%[89ABab][0-9A-Fa-f])+)")

# integer and its derived types: (min, max), None for no bound
INTEGER_TYPES = {
    "integer": (None, None), "nonNegativeInteger": (0, None), "positiveInteger": (1, None),
    "nonPositiveInteger": (None, 0), "negativeInteger": (None, -1),
    "long": (-2**63, 2**63 - 1), "int": (-2**31, 2**31 - 1), "short": (-2**15, 2**15 - 1),
    "byte": (-128, 127), "unsignedLong": (0, 2**64 - 1), "unsignedInt": (0, 2**32 - 1),
    "unsignedShort": (0, 2**16 - 1), "unsignedByte": (0, 255)}
TYPES = tuple(INTEGER_TYPES) + ("decimal", "double", "float", "boolean")
LITERAL = re.compile(r'"((?:[^"\\]|\\.)*)"\^\^<%s(%s)>' % (re.escape(XSD), "|".join(TYPES)))
DT = "^^<%s" % XSD

RE_INTEGER = re.compile(r"^[+-]?[0-9]+$")
RE_DECIMAL = re.compile(r"^[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)$")
RE_FLOAT = re.compile(r"^([+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]+)?|[+-]?INF|NaN)$")


def _decode(m):
    s = m.group(0)
    try:
        text = bytes(int(h, 16) for h in s[1:].split("%")).decode("utf-8")
    except (UnicodeDecodeError, ValueError):
        return s
    # only characters that the IRI-safe version keeps (ucschar: not ASCII, not a surrogate)
    return text if all(ord(c) > 0x7F for c in text) else s


def iri(m):
    t = m.group(0)
    return UTF8.sub(_decode, t) if "%" in t else t


def _scientific(f, digits=None):
    """A finite non-zero float as XSD's canonical scientific form: one non-zero digit
    before the point, at least one after, then the exponent (1.5E1). digits: the shortest
    decimal digits of the value (repr of a double by default)."""
    sign, ds, exp = decimal.Decimal(digits or repr(f)).as_tuple()
    ds = "".join(map(str, ds))
    e = exp + len(ds) - 1
    ds = ds.rstrip("0") or "0"
    return "%s%s.%sE%d" % ("-" if sign else "", ds[0], ds[1:] or "0", e)


def canonical_double(lex):
    """The XSD 1.1 canonical form of an xsd:double: INF, -INF, NaN, or a mantissa of one
    non-zero digit before the point (at least one after) and an exponent: 1.5E1, 0.0E0.
    A form outside the lexical space is returned as it is."""
    if not RE_FLOAT.match(lex):
        return lex
    if lex in ("INF", "+INF", "-INF", "NaN"):
        return lex.lstrip("+")
    f = float(lex)
    if f in (float("inf"), float("-inf")):
        return "INF" if f > 0 else "-INF"
    if f == 0:
        return "-0.0E0" if lex.lstrip().startswith("-") else "0.0E0"
    return _scientific(f)


def canonical_float(lex):
    """The canonical form of an xsd:float: the value rounded to single precision, written
    with the fewest digits that give it back, in the form of canonical_double."""
    if not RE_FLOAT.match(lex):
        return lex
    if lex in ("INF", "+INF", "-INF", "NaN"):
        return lex.lstrip("+")
    f = float(lex)
    if abs(f) >= 3.4028235677973366e38 and abs(f) != float("inf"):
        f = float("inf") if f > 0 else float("-inf")   # rounds to infinity in single precision
    if f in (float("inf"), float("-inf")):
        return "INF" if f > 0 else "-INF"
    x = struct.unpack("f", struct.pack("f", f))[0]
    if x == 0:
        return "-0.0E0" if lex.startswith("-") else "0.0E0"
    for p in range(1, 10):
        s = "%.*e" % (p - 1, x)
        if struct.unpack("f", struct.pack("f", float(s)))[0] == x:
            return _scientific(x, s)
    return _scientific(x)


def canonical_decimal(lex):
    """The canonical form of an xsd:decimal: no sign for a positive value, no leading or
    trailing zero, no point for an integral value (XSD 1.1: 1, 1.5, -0.25); None when the
    form is outside the lexical space."""
    if not RE_DECIMAL.match(lex):
        return None
    d = decimal.Decimal(lex)
    if d == 0:
        return "0"
    return format(d.normalize(), "f")


def canonical_integer(lex, datatype="integer"):
    """The canonical form of xsd:integer or one of its derived types (bounds checked);
    None when the form is outside the lexical space."""
    if not RE_INTEGER.match(lex):
        return None
    n = int(lex)
    lo, hi = INTEGER_TYPES[datatype]
    if (lo is not None and n < lo) or (hi is not None and n > hi):
        return None
    return str(n)


def canonical_value(lex, datatype):
    """The canonical form of a literal of a numeric or boolean XSD datatype (full IRI or
    local name), or None when the datatype is none of them or the lexical form is not valid
    for it."""
    t = str(datatype or "")
    if t.startswith(XSD):
        t = t[len(XSD):]
    elif ":" in t:
        return None
    if t == "boolean":
        return {"true": "true", "1": "true", "false": "false", "0": "false"}.get(lex)
    if t in INTEGER_TYPES:
        return canonical_integer(lex, t)
    if t == "decimal":
        return canonical_decimal(lex)
    if t in ("double", "float"):
        c = (canonical_double if t == "double" else canonical_float)(lex)
        return c if RE_FLOAT.match(lex) else None
    return None


def _literal(m):
    lex, t = m.group(1), m.group(2)
    if "\\" in lex:          # an escaped character: no number nor boolean
        return m.group(0)
    c = canonical_value(lex, t)
    return m.group(0) if c is None else '"%s"^^<%s%s>' % (c, XSD, t)


def literals(text):
    """A line of N-Quads with its numeric and boolean literals in canonical form."""
    return LITERAL.sub(_literal, text) if DT in text else text


def line(text):
    if "%" in text:
        text = IRI.sub(iri, text)
    return literals(text)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    f = literals if "--literals" in argv else line
    out = sys.stdout
    for l in sys.stdin:
        out.write(f(l))


if __name__ == "__main__":
    main()
