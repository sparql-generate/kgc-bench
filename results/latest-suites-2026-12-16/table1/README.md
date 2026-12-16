# Table 1 of the article on the suites of 2026-12-16: RML engines

Staging of the RML-engine rows of the conformance results on the suites of 2026-12-16
(`build/third_party-2026-12-16`, now pinned in `versions.env`). SPARQL-Generate and
pysparql-generate: `../../translator-0.5.5/`.

## Files

- `released/conformance.csv`: the 14 RML engine entries of `results/conformance.csv` (mode `rml`),
  574 rows each (Typhon-RML 394: no SQL track, as before): the published rows of the cases whose
  files did not change, plus the 22 new or changed cases of `../rml-engines/conformance.csv`
  (RMLSTC0006a and RMLTC0035a-JSON measured with the harness 8dce07d, the others with d5b3777).
  Checked against the case lists of the new suites (`harness.conformance.cases`): no case missing,
  no case of the earlier suites left, no duplicate. Copied into `results/conformance.csv`.
- `released/sdm-rdfizer-4.7.5.14/conformance.csv`: SDM-RDFizer 4.7.5.14, the best release of
  Table 1, on the six CG suites of 2026-12-16 (installed as in `results/versions/README.md`).
- `patched-current-sets/<engine>/conformance.csv`: with all the patches of
  `scripts/patches/<engine>/` (what `scripts/patches/build.sh` builds): Morph-KGC 9, SDM-RDFizer 7,
  RMLMapper 5, measured in full on the eight suites; RPT, RocketRML, FlexRML, BURP, CARML (fno):
  their published patched rows for the unchanged cases plus the 22 cases; RPT's SQL tracks measured
  again on rc8+patched (the published ones were rc7+patched: same statuses); RMLStreamer: its
  published rows (rml-test-cases, SQL) with RMLSTC0006a measured again. Copied into
  `results/patched/<engine>/patched/` (CARML: `results/patched/carml/fno/`).
- `patched-published-sets/<engine>/conformance.csv`: the same, but Morph-KGC with its first 8
  patches, SDM-RDFizer 6, RMLMapper 4 (the sets of the published patched rows and of Table 1):
  their published patched rows plus the 22 cases measured with these sets
  (`patched/<engine>/published-set-22/`).

## The patch sets

The published patched rows (`results/patched/*/patched/`, 2026-11-26/27) and the "+ n" of Table 1
(34) are: SDM-RDFizer 6, BURP 2, CARML 1, RMLMapper 4, FlexRML 2, Morph-KGC 8, RPT 4, RocketRML 6,
RMLStreamer 1. Three patches were added to `scripts/patches/` on 2026-11-27 after those
measurements, for the self-joins of GTFS-Madrid-Bench (STOP_TIMES joined with itself on trip_id):

- Morph-KGC 0009 and SDM-RDFizer 0007, self-join-subjects (commit 498c883; morph-kgc#416 and
  SDM-RDFizer#134, both merged, PULL-REQUESTS.md "later fixes"): a self join is replaced by the row
  itself only when one of its subjects depends on the join references only; otherwise each row is
  joined with every row of the same join values (RMLTC0033a, new in RML-Core, kg-construct/rml-core#279).
- RMLMapper 0005, self-join-child (commit bf9f33a; RMLio/rmlmapper-java#288, an issue, no PR): the
  self-join elimination reads the child subject map from the child triples map; it then applies
  (GTFS scale 1 finishes); a performance fix.

Measured effect on the suites of 2026-12-16: Morph-KGC 0009 gains RMLTC0033a-JSON and
RMLTC0021a-JSON (an unchanged case); SDM-RDFizer 0007 changes nothing (RMLTC0033a fails earlier,
`KeyError`); RMLMapper 0005 changes nothing. `patched-current-sets/` is what the repository's
scripts reproduce, and is the content now in `results/patched/`.

## Table 1 numbers

### published patch sets (34)
| Engine | Core | IO | FNML | CC | star | LV | All | files | SQL |
|---|---|---|---|---|---|---|---|---|---|
| BURP 0.1.3 + 2 | 80 | 69->74 | 17->21 | 35 | 1 | 41 | 243->252 | 24 | 42 |
| SDM-RDFizer + 6 | 70->74 | 66->68 | 17 | 34 | 18 | 39 | 244->250 | 76->88 | 62->77 |
| CARML 1.5.0 + 1 | 82 | 61 | 7->21 | 31 | 0 | 41 | 222->236 | 96 | 71 |
| CARML 1.5.0, reactive + 1 | 82 | 61 | 7->21 | 31 | 0 | 41 | 222->236 | 93 | 39 |
| MappingWeaver-java 0.3.0^b | 75 | 21 | 19 | 0 | 2 | 41 | 158 | 76 | 42 |
| RMLMapper 8.1.0 + 4 | 50->75 | 18->54 | 6 | 0 | 0 | 10 | 84->145 | 117 | 165 |
| FlexRML 3.1.0 + 2 | 80 | 11->17 | 17->21 | 0 | 0 | 10 | 118->128 | 84->111 | 30 |
| Morph-KGC 2.10.0 + 8 | 19->68 | 2->14 | 5->12 | 0 | 2 | 10 | 38->106 | 97->103 | 88->87 |
| RMLMapper 8.1.0^b | 50 | 18 | 6 | 0 | 0 | 21 | 95 | 117 | 165 |
| RPT 2.0.0-rc8 + 4 | 19->62 | 6->15 | 5 | 0 | 2 | 10 | 42->94 | 91 | 30 |
| RocketRML 3.0.0 + 6 | 18 | 3 | 5 | 0 | 2 | 10 | 38 | 93->114 | 30 |
| RMLStreamer 2.5.0 + 1 | n.s. | n.s. | n.s. | n.s. | n.s. | n.s. | n.s. | 114->117 | 32 |

### current patch sets (37)
| Engine | Core | IO | FNML | CC | star | LV | All | files | SQL |
|---|---|---|---|---|---|---|---|---|---|
| BURP 0.1.3 + 2 | 80 | 69->74 | 17->21 | 35 | 1 | 41 | 243->252 | 24 | 42 |
| SDM-RDFizer + 7 | 70->74 | 66->68 | 17 | 34 | 18 | 39 | 244->250 | 76->88 | 62->77 |
| CARML 1.5.0 + 1 | 82 | 61 | 7->21 | 31 | 0 | 41 | 222->236 | 96 | 71 |
| CARML 1.5.0, reactive + 1 | 82 | 61 | 7->21 | 31 | 0 | 41 | 222->236 | 93 | 39 |
| MappingWeaver-java 0.3.0^b | 75 | 21 | 19 | 0 | 2 | 41 | 158 | 76 | 42 |
| RMLMapper 8.1.0 + 5 | 50->75 | 18->54 | 6 | 0 | 0 | 10 | 84->145 | 117 | 165 |
| FlexRML 3.1.0 + 2 | 80 | 11->17 | 17->21 | 0 | 0 | 10 | 118->128 | 84->111 | 30 |
| Morph-KGC 2.10.0 + 9 | 19->70 | 2->14 | 5->12 | 0 | 2 | 10 | 38->108 | 97->103 | 88->87 |
| RMLMapper 8.1.0^b | 50 | 18 | 6 | 0 | 0 | 21 | 95 | 117 | 165 |
| RPT 2.0.0-rc8 + 4 | 19->62 | 6->15 | 5 | 0 | 2 | 10 | 42->94 | 91 | 30 |
| RocketRML 3.0.0 + 6 | 18 | 3 | 5 | 0 | 2 | 10 | 38 | 93->114 | 30 |
| RMLStreamer 2.5.0 + 1 | n.s. | n.s. | n.s. | n.s. | n.s. | n.s. | n.s. | 114->117 | 32 |


SDM-RDFizer: released = 4.7.5.14 on the six CG suites (4.7.5.15.4.1: 65, 66, 17, 34, 18, 39 =
239), files 76 and SQL 62 unchanged (rml-test-cases did not change). On the suites of
2026-11-22, with the current harness, 4.7.5.14 gives RML-IO 65, not the 64 of Table 1 (RMLSTC0006a
passes since the harness gives it a database): All 241, not 240.

Ranks (All with patches, ties by files + SQL): BURP 252 now before SDM-RDFizer 250 (tied at 247
before, SDM-RDFizer first on files + SQL); RMLMapper with RMLViewer (95) now before RPT + 4 (94).
CARML and CARML-reactive tie at 236 (CARML first on files + SQL). The other ranks do not change.
