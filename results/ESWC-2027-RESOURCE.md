# Results reported in the ESWC 2027 Resources Track paper

The paper "SPARQL-Generate 2: Language, Engines and Tooling for Knowledge Graph and Text
Generation" (ESWC 2027 Resources Track) reports the results below, all taken from the raw files
of this release (kgc-bench 0.2.2). The folders `results/iot-*` are the results directories of the
dedicated server (Intel Xeon E-2146G, 6 cores, 12 threads, one campaign at a time) as fetched on
the date in their name. A fetch also copies the results fetched before it, hence nested copies
such as `results/iot-2026-11-29/iot-2026-11-27-table4/`: the paths below are those the paper
uses.

## Conformance table (RML test suites)

| Rows | File | Selection |
|---|---|---|
| SPARQL-Generate 2.6.4 and pysparql-generate 0.4.4, translated by rml-to-sparql-generate 0.5.4 | `results/conformance.csv` | `engine` = `sg-java`, `pysparql-generate`; `mode` = `translated` |
| The RML engines as released, CARML, MappingWeaver-java, RMLMapper with RMLViewer | `results/conformance.csv` | `mode` = `rml`; a case passes when `status` = `PASS` (judge by value, `by_value`) |
| The RML engines with the patches written for them (`x → y`) | `results/patched/<engine>/patched/conformance.csv` | `results/patched/README.md` lists the patches and their bases |
| CARML with its patch (`+ 1`) | `results/patched/carml/fno/conformance.csv` | |
| Hand-written queries (99 and 61 valid cases) | `results/conformance.csv` | `engine` = `sg-java`, `mode` = `hand` |

## GTFS-Madrid-Bench table

| Rows | Folder (`perf.csv`, `perf-runs.csv`, `machine.json`) | Campaign |
|---|---|---|
| SPARQL-Generate 2.6.4 and pysparql-generate 0.4.4, translated and hand-written | `results/iot-2026-11-29/` | `2026-11-29-latest` |
| Morph-KGC (32 and 4 processes), RPT, RMLMapper, BURP, RMLStreamer, ShExML, SPARQL Anything | `results/iot-2026-11-27-table4/kgc-bench/results/` | `2026-11-27-table4` |
| FlexRML, SDM-RDFizer and RocketRML with their patches | `results/iot-2026-11-29/patched/<engine>/iot-2026-11-27-v2/` | `2026-11-27-v2` |
| RMLMapper with the fix of its issue #288 (table caption) | `results/iot-2026-11-29/patched/rmlmapper/iot-2026-11-28-v3/` | `2026-11-28-v3` |
| Runs stopped at the time limit: triples written before the stop | `results/iot-2026-11-29/dnf-2026-11-30-dnf/` | `2026-11-30-dnf` |

`perf.csv` has one row per cell: `wall_median_s` is the median of the five cold runs and
`rss_mb` the peak memory of the fastest one; `perf-runs.csv` has every run, with its peak
memory and the one-minute load average before it (`load1`). The paper reports the median peak
memory of the five runs, computed from `perf-runs.csv`. Over the 36 cells of the table that have
five runs, the range of the five times (maximum minus minimum) is at most 10% of their median
in 28 cells, and at most 21% in all (FlexRML at scale 1: 0.139 to 0.170 s).
