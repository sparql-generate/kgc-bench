# Where the time of the translated GTFS query goes (2026-12-16)

A complementary experiment on the dedicated server (Intel Xeon E-2146G, same settings as the
campaigns of `results/iot-*`: 24 GB, CPUs 2-11): GTFS-Madrid-Bench, CSV distribution, scale 10,
five cold runs per cell, time without the translation. The query that rml-to-sparql-generate 0.5.5
generates from the official mapping is rewritten towards the hand-written query
(`workloads/gtfs/gtfs-csv.rqg`), one construct at a time, and run by pysparql-generate 0.4.5 and
SPARQL-Generate 2.6.4. Every variant gives the same set of triples as the translated query
(3 959 530 distinct triples; `sort -u | md5sum`).

| Query | pysparql-generate (s) | SPARQL-Generate (s) | File |
|---|---|---|---|
| translated | 5.04 | 15.55 | `results.json` |
| translated, IRI-safe expressions reduced to `ENCODE_FOR_URI(STR(x))` (52) | 4.47 | 14.20 | `results.json` |
| hand-written | 2.84 | 8.94 | `results.json` |
| translated (second series) | 4.96 | 15.62 | `results2.json` |
| without the checks of the CSV headers (13 `iter:CSVHeaders` sub-queries) | 4.87 | 16.41 | `results2.json` |
| one key graph: the 9 `FROM GENERATE` of the joins moved into one of the outermost query | 4.84 | 16.08 | `results2.json` |
| the three changes above together | 4.21 | 13.97 | `results2.json` |
| translated (third series) | 5.05 | 15.60 | `results3.json` |
| terms in the template: no `BIND`, a constant or variable as is, any other expression as `?{expr}` (19 sub-queries) | 6.56 | 12.38 | `results3.json` |
| no batch size: `iter:CSV(<f>, 10000, ...)` becomes `iter:CSV(<f>, ...)` (28) | 4.93 | 15.50 | `results3.json` |
| the five changes together | 4.05 | 11.77 | `results3.json` |

Of the gap between the translated and the hand-written query (2.2 s for pysparql-generate, 6.7 s
for SPARQL-Generate), the IRI-safe expressions account for about a quarter and a fifth. Writing the
terms in the template halves the gap of SPARQL-Generate, and slows pysparql-generate down. The
batch size, the header checks and the key graphs have no measurable effect. With the five changes,
55 % and 42 % of the gap remain.

Files: `scripts/measure.py` (first series), `scripts/measure2.py` and `scripts/measure3.py` (the
rewrites: `simplify`, `drop_headers`, `one_key_graph`, `inline_terms`, `no_batch`), run from the
root of kgc-bench by `scripts/iot-run19.sh` to `iot-run21.sh` (which expect the measure scripts in
the home directory, as `measure-iri-safe.py`, `measure2.py` and `measure3.py`); `run19.log` to
`run21.log`: every run (status, wall time in s, peak memory in MB) and the output comparisons.
