# Results reported in the ESWC 2027 Resources Track paper

The paper "SPARQL-Generate 2: Language, Engines and Tooling for Knowledge Graph and Text
Generation" (ESWC 2027 Resources Track) reports the results below, all taken from the raw files
of release 0.2.4 of kgc-bench. The folders `results/iot-*` are the results directories of the
dedicated server (Intel Xeon E-2146G, 6 cores, 12 threads, one campaign at a time) as fetched on
the date in their name. A fetch also copies the results fetched before it, hence nested copies
such as `results/iot-2026-11-29/iot-2026-11-27-table4/`: the paths below are those the paper
uses. In `perf.csv` and `perf-runs.csv`, the column `campaign` gives the campaign of each row.

## Conformance table (RML test suites)

The suites are pinned in `versions.env`: rml-test-cases at 803dd3e, and the suites of the W3C
KG-Construct Community Group at their heads of 2026-12-16 (RML-Core 85 cases, RML-IO 76).

| Rows | File | Selection |
|---|---|---|
| SPARQL-Generate 2.6.4 and pysparql-generate 0.4.5, translated by rml-to-sparql-generate 0.5.5 | `results/conformance.csv` | `engine` = `sg-java`, `pysparql-generate`; `mode` = `translated` |
| The RML engines as released, CARML 1.5.0, MappingWeaver-java, RMLMapper with RMLViewer | `results/conformance.csv` | `mode` = `rml`; a case passes when `status` = `PASS` (judge by value, `by_value`) |
| SDM-RDFizer 4.7.5.14, its best release (table note) | `results/latest-suites-2026-12-16/table1/released/sdm-rdfizer-4.7.5.14/conformance.csv` | |
| The RML engines with the 37 patches written for them (`x → y`, `+ n`) | `results/patched/<engine>/patched/conformance.csv` | `results/patched/README.md` lists the patches and their bases; `results/latest-suites-2026-12-16/table1/README.md` how the rows were measured on the suites of 2026-12-16 |
| CARML with its patch (`+ 1`) | `results/patched/carml/fno/conformance.csv` | |
| Hand-written queries (99 and 60 valid cases) | `results/conformance.csv` | `engine` = `sg-java`, `mode` = `hand` (`TODO`: the 7 valid RML-Core cases added in December 2026, without a query yet) |

## GTFS-Madrid-Bench table

| Rows | Folder (`perf.csv`, `perf-runs.csv`, `machine.json`) | Campaign |
|---|---|---|
| SPARQL-Generate 2.6.4 and pysparql-generate 0.4.5, translated by rml-to-sparql-generate 0.5.5 | `results/iot-2026-12-16/` | `2026-12-16-translator-0.5.5` |
| SPARQL-Generate 2.6.4, hand-written | `results/iot-2026-11-29/` | `2026-11-29-latest` (the runs of 2026-11-29 09:00 at scales 1 and 10, the first of its two series) |
| pysparql-generate 0.4.5, hand-written; RPT 2.0.0-rc8 | `results/iot-2026-12-14/` | `2026-12-14-releases` (RPT at scale 1: `2026-12-14-releases-rpt1`) |
| Morph-KGC (24 processes, its default on this 12-thread server, and 4), RMLMapper, BURP, RMLStreamer, ShExML, SPARQL Anything | `results/iot-2026-11-27-table4/kgc-bench/results/` | `2026-11-27-table4` |
| FlexRML 3.2.0, the release that includes its two patches | `results/iot-2026-12-16b/` | `2026-12-16-flexrml-3.2.0` |
| SDM-RDFizer and RocketRML with their patches (and FlexRML 3.1.0 with its two, before 3.2.0) | `results/iot-2026-11-29/patched/<engine>/iot-2026-11-27-v2/` | `2026-11-27-v2` (FlexRML and SDM-RDFizer at scales 1 and 10: the runs of 2026-11-27 12:00, the first of two series) |
| RMLMapper with the fix of its issue #288 (no longer in the paper) | `results/iot-2026-11-29/patched/rmlmapper/iot-2026-11-28-v3/` | `2026-11-28-v3` |
| Runs stopped at the time limit: triples written before the stop | `results/iot-2026-11-29/dnf-2026-11-30-dnf/` | `2026-11-30-dnf` |
| Section 8, the complementary experiment: variants of the translated query at scale 10 (text, not the table) | `results/iot-2026-12-16-query-variants/` (its README) | `2026-12-16-iri-safe`, `2026-12-16-join-keys-headers`, `2026-12-16-terms-batches` |

`perf.csv` has one row per cell: `wall_median_s` is the median of the five cold runs and
`rss_mb` the peak memory of the fastest one; `translation_s` is the time of the translation of
the mapping, timed apart and added to the time of the translated rows in the paper.
`perf-runs.csv` has every run, with its peak memory and the one-minute load average before it
(`load1`). The paper reports the median peak memory of the five runs, computed from
`perf-runs.csv`. Over the 36 cells of the table that have five runs, the range of the five times
(maximum minus minimum) is at most 10% of their median in 29 cells, and at most 26% in all
(FlexRML 3.2.0 at scale 1: 0.134 to 0.173 s).
