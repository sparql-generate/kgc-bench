"""The datatype-aware canonical forms of the benchmark, in one place: the conformance judge
(harness.rdfcompare.equal_by_value) and the fingerprints of the performance runs
(harness.rdfcompare.digest) both use them, so that they agree.

As a filter of canonical N-Quads (stdin to stdout), applied before a fingerprint:

- `--literals`: every literal of a numeric or boolean XSD datatype whose lexical form is
  valid for its datatype is respelled in its canonical form; a lexical form the datatype
  refuses is left as it is, so it still differs (a fault). This is the equality by value of
  the judge (Maxime, 2026-11-28: strict on the definition of the datatype rather than on the
  lexical forms of the expected outputs): "3.4916E4" and "34916" as xsd:double, "0" and
  "false" as xsd:boolean, "01" and "1" as xsd:integer, "2009-10-10T12:12:22.0" and
  "2009-10-10T12:12:22" as xsd:dateTime (also xsd:date and xsd:time). RML-Core's natural RDF lexical form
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
TYPES = tuple(INTEGER_TYPES) + ("decimal", "double", "float", "boolean", "dateTime", "date", "time")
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


RE_DATETIME = re.compile(r"^(-?[0-9]{4,})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})"
                         r"(\.[0-9]+)?(Z|[+-][0-9]{2}:[0-9]{2})?$")
RE_DATE = re.compile(r"^(-?[0-9]{4,})-([0-9]{2})-([0-9]{2})(Z|[+-][0-9]{2}:[0-9]{2})?$")
RE_TIME = re.compile(r"^([0-9]{2}):([0-9]{2}):([0-9]{2})(\.[0-9]+)?(Z|[+-][0-9]{2}:[0-9]{2})?$")


def _fraction(f):
    """The fractional seconds without trailing zeros ('' for none: '.0' is '')."""
    f = (f or "").rstrip("0")
    return "" if f in ("", ".") else f


def _tz_minutes(tz):
    if tz in ("Z", "+00:00", "-00:00"):
        return 0
    sign = -1 if tz[0] == "-" else 1
    h, m = int(tz[1:3]), int(tz[4:6])
    if h > 14 or m > 59 or (h == 14 and m):
        raise ValueError(tz)
    return sign * (h * 60 + m)


def canonical_datetime(lex):
    """The canonical form of an xsd:dateTime: fractional seconds without trailing zeros, a
    time zone converted to UTC and written Z (XSD 1.1); None outside the lexical space.
    Years outside 1-9999 and 24:00:00 keep their time zone as written."""
    import datetime
    m = RE_DATETIME.match(lex)
    if not m:
        return None
    y, mo, d, h, mi, sec, frac, tz = m.groups()
    try:
        if h == "24":
            if mi != "00" or sec != "00" or _fraction(frac):
                return None
            datetime.date(int(y), int(mo), int(d))
            return "%s-%s-%sT24:00:00%s" % (y, mo, d, "Z" if tz and _tz_minutes(tz) == 0 else tz or "")
        t = datetime.datetime(int(y), int(mo), int(d), int(h), int(mi), int(sec))
        if tz is not None:
            off = _tz_minutes(tz)
            t = t - datetime.timedelta(minutes=off)
            return t.strftime("%Y-%m-%dT%H:%M:%S") + _fraction(frac) + "Z"
        return "%s-%s-%sT%s:%s:%s%s" % (y, mo, d, h, mi, sec, _fraction(frac))
    except (ValueError, OverflowError):
        # out of datetime's range (years), or an invalid date or time zone
        try:
            int(y), _tz_minutes(tz) if tz else 0
        except ValueError:
            return None
        if not (1 <= int(mo) <= 12 and 1 <= int(d) <= 31 and int(h) < 24 and int(mi) < 60
                and int(sec) < 60) or 1 <= int(y) <= 9999:
            return None
        return "%s-%s-%sT%s:%s:%s%s%s" % (y, mo, d, h, mi, sec, _fraction(frac), tz or "")


def canonical_date(lex):
    """xsd:date: its lexical form if valid (a date's time zone is part of its value and is
    not normalised), with +00:00 and -00:00 written Z; None outside the lexical space."""
    import datetime
    m = RE_DATE.match(lex)
    if not m:
        return None
    y, mo, d, tz = m.groups()
    try:
        if 1 <= int(y) <= 9999:
            datetime.date(int(y), int(mo), int(d))
        if tz:
            _tz_minutes(tz)
    except ValueError:
        return None
    return "%s-%s-%s%s" % (y, mo, d, "Z" if tz and _tz_minutes(tz) == 0 else tz or "")


def canonical_time(lex):
    """xsd:time: fractional seconds without trailing zeros, a time zone converted to UTC and
    written Z; None outside the lexical space."""
    m = RE_TIME.match(lex)
    if not m:
        return None
    h, mi, sec, frac, tz = m.groups()
    if int(mi) > 59 or int(sec) > 59 or int(h) > 24 or (int(h) == 24 and (mi, sec) != ("00", "00")):
        return None
    try:
        off = _tz_minutes(tz) if tz else None
    except ValueError:
        return None
    if off is None:
        return "%s:%s:%s%s" % (h, mi, sec, _fraction(frac))
    total = (int(h) * 60 + int(mi) - off) % (24 * 60)
    return "%02d:%02d:%s%sZ" % (total // 60, total % 60, sec, _fraction(frac))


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
    if t == "dateTime":
        return canonical_datetime(lex)
    if t == "date":
        return canonical_date(lex)
    if t == "time":
        return canonical_time(lex)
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
