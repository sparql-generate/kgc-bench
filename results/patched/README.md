# RML engines with proposed patches

Conformance of each RML engine as released (`released/`, the rows of
`results/conformance.csv`) and built with the patches of `scripts/patches/<engine>/`
(`patched/`; `patched-N/`: the first N patches only). Each patch fixes one
non-conformance to the RML specifications or to the test cases of the W3C KG-Construct CG,
with tests in the engine's own suite, and is written to be proposed upstream; none is
published by this repository. These are never the scores of a release.

Rule: the published one (an empty output counts as an error reported for a case that
expects an error). Suites: those pinned in `versions.env`, the heads of 2026-12-16 for `patched/`,
`released/` and `carml/fno/`; the other variants (`patched-N/`, `upstream-*`, `pr-*`) are on the
suites of 2026-11-22 (RML-Core 76 cases, RML-IO 73). Measured on 2026-11-26/27 with
`scripts/patches/measure.sh`, then on 2026-12-16 (harness 8dce07d): Morph-KGC, SDM-RDFizer and
RMLMapper with all the patches of `scripts/patches/<engine>/` on the eight suites; for the other
engines, whose patches did not change, the 22 cases new or changed in the suites of 2026-12-16,
the rows of the other cases kept (their files did not change). Table by
`python scripts/patches/summary.py`.

| engine | base of the patches | patches (scripts/patches/<engine>/) |
|---|---|---|
| Morph-KGC | main 979ade7 (2.10.0 + unreleased commits) | relative-path-source, json-natural-datatypes, base-iri, fno-parameter-predicates, json-bracket-references, uri-term-type, constant-literal-annotations, join-term-maps, self-join-subjects |
| SDM-RDFizer | master b8c71fd (4.7.5.15.4.1) | base-iri, join-term-maps (fixed upstream, unreleased: for measurement only), postgres-port, natural-datatypes, language-map-reference, reference-iri, self-join-subjects |
| RPT | R2-RML-Toolkit develop b640973, classes compiled against the 2.0.0-rc8 jar (`patched-3/`: rc7) | blank-node-sources, language-map, uri-term-type, join-term-maps |
| RMLMapper | development 86e961d7 (8.1.0 + #270) | natural-datatypes-json, json-bracket-references, target-compression, join-term-maps, self-join-child |
| FlexRML | 3.1.0 | no-natural-datatype-for-csv-xml, fno-parameter-iri |
| BURP | main 906bb5a (0.1.3) | fno-parameter-iri, target-compression |
| RocketRML | 3.0.0 (npm package, src/ hunks) | join-empty-values, join-duplicates, double-lexical-form, stream-nquads, graph-maps, multiple-classes |
| RMLStreamer | development 1f4dbad (2.5.0 + two cosmetic commits) | graph-map-union (measured on rml-test-cases only: it does not read the CG vocabulary) |

`rmlmapper/gtfs/perf.csv`: GTFS-Madrid-Bench with the five RMLMapper patches, one run per scale,
on 2026-11-27 (shared machine, load average about 20). `self-join-child` (RMLio/rmlmapper-java#288,
no PR) makes `MappingOptimizer.eliminateSelfJoins` read the child subject map from the child
triples map: the self-join shapes -> shapePoints of the GTFS mapping is then eliminated. Scale 1:
`gtfs` 28.5 s, 1.6 GB, `gtfs-inverted` (the mapping style of main 3fca38b) 15.2 s, 4.2 GB, both
outputs equal to the reference (Morph-KGC 2.10.0 of campaign iot-2026-11-27-v2, SPARQL-Generate
2.6.2 run in the same invocation); 8.1.0 does not finish `gtfs` scale 1 within 600 s.
Scale 10: neither workload finishes within 600 s (1.8 GB and 8.9 GB at the limit), so scale 100
was not run. The fifth patch changes no conformance status (suites of 2026-12-16); its test in RMLMapper's suite
(`MappingOptimizationsTest`, a self-join whose child subject uses only the join reference is
eliminated, with the same output) passes.

`rocketrml/gtfs/perf.csv`: GTFS-Madrid-Bench with the RocketRML patches, output checked by
fingerprint against Morph-KGC: scale 1 (all six patches) 7 s, 0.6 GB; scale 10 (the first four)
105 s, 4.2 GB; both outputs equal to the reference.

`sdm-rdfizer/gtfs/perf.csv`: GTFS-Madrid-Bench with the six SDM-RDFizer patches, one run per
scale, fingerprint equal to the reference's (Morph-KGC 2.10.0, campaign iot-2026-11-27-table4
of `main`): scale 1 6.9 s, 0.2 GB; scale 10 62 s, 0.9 GB; scale 100 867 s, 8.5 GB (time limit
raised to 1800 s: at 600 s it timed out under a load of 28 on the shared machine; the release
took 513 s in the main campaign, with a wrong output). Without `reference-iri` the output does not parse
(`<https:%2F%2Fwww.crtm.es>`, references with `rr:termType rr:IRI`); the other five patches do
not touch that encoding. `harness.perf` now gives `KGC_BENCH_PYTHONPATH_<ENGINE>` to the engine's
processes and `KGC_BENCH_PATCHES` to the version column, as `harness.conformance` does: the
earlier `sdm-rdfizer/gtfs` row (scale 1, wrong output) was the release.

**SQL tracks** of rml-test-cases (suite `rml-test-cases-sql`, columns `sql …`, outside the
total) and RMLSTC0006a, measured 2026-11-27 on the default ports (one server per kind at a
time, `harness.database`); `released/` holds the rows of `results/conformance.csv`. No patch
changes a score on them, but for Morph-KGC:

- SDM-RDFizer, RMLMapper, BURP, RMLStreamer: the same statuses as the release, case by case.
  `postgres-port` of SDM-RDFizer has no effect on the default port (it matters on another).
  BURP reads the SQL source of the CG vocabulary (RMLSTC0006a passes) but not the legacy
  vocabulary of these tracks: its 14 PASS are cases that expect an error. RMLStreamer times
  out (120 s) on most cases, released or patched;
- Morph-KGC: RMLTC0019a and RMLTC0020a pass on the three tracks with `base-iri` (0020a-PostgreSQL
  excepted), and RMLTC0009a-b (a referencing object map between two tables) fail. The latter is
  a regression of `main` 979ade7 itself, without any patch, not of the patches (each prefix of
  the patch stack, checked on MySQL); 2.10.0 passes them. The patched installation needs
  SQLAlchemy >= 2.0.42 for its pandas 3 (`scripts/patches/build.sh`);
- FlexRML, RocketRML, RPT: no SQL source, released or patched ("No logical source path
  found", "SQL2008Table not supported", RPT's "No resource manager configured for query execution"); their PASS are
  cases that expect an error.

| engine | variant | version | rml-test-cases | rml-core | rml-io | rml-fnml | rml-cc | rml-star | rml-lv | total | sql PostgreSQL | sql MySQL | sql SQLServer |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| burp | patched-1 | BURP 0.1.3+patched [patches: fno-parameter-iri] | 24/117 | 76/76 | 68/73 | 21/22 | 35/35 | 1/18 | 41/41 | 266 | — | — | — |
| burp | patched | BURP 0.1.3+patched [patches: Accept the parameter IRI of idlab-fn functions, Read the compression and encoding of a logical target on]; BURP 0.1.3+patched [patches: fno-parameter-iri, target-compression] | 24/117 | 80/85 | 74/76 | 21/22 | 35/35 | 1/18 | 41/41 | 276 | 14/60 | 14/60 | 14/60 |
| burp | released | BURP 0.1.3 | 24/117 | 80/85 | 69/76 | 17/22 | 35/35 | 1/18 | 41/41 | 267 | 14/60 | 14/60 | 14/60 |
| carml | fno | CARML 1.5.0+fno [patches: Register FnO function implementations in the CLI] [patches: Register FnO function implementations in the CLI]; CARML-reactive 1.5.0+fno [patches: Register FnO function implementations in the CLI] [patches: Register FnO function implementations in the CLI] | 189/234 | 164/170 | 122/152 | 42/44 | 62/70 | 0/36 | 82/82 | 661 | 64/120 | 23/120 | 23/120 |
| flexrml | patched-1 | FlexRML 3.1.0+patched [patches: no-natural-datatype-for-csv-xml] | 111/117 | 76/76 | 17/73 | 17/22 | 0/35 | 0/18 | 10/41 | 231 | — | — | — |
| flexrml | patched | FlexRML 3.1.0+patched [patches: Give natural datatypes to JSON references only, Accept the parameter IRI of idlab-fn:toUpperCaseURL]; FlexRML 3.1.0+patched [patches: no-natural-datatype-for-csv-xml, fno-parameter-iri] | 111/117 | 80/85 | 17/76 | 21/22 | 0/35 | 0/18 | 10/41 | 239 | 10/60 | 10/60 | 10/60 |
| flexrml | released | FlexRML 3.1.0 | 84/117 | 80/85 | 11/76 | 17/22 | 0/35 | 0/18 | 10/41 | 202 | 10/60 | 10/60 | 10/60 |
| morph-kgc | patched-1 | Morph-KGC 2.10.0 [patches: main 979ade7, relative-path-source] | 97/117 | 36/76 | 8/73 | 5/22 | 0/35 | 2/18 | 10/41 | 158 | — | — | — |
| morph-kgc | patched-2 | Morph-KGC 2.10.0 [patches: main 979ade7, relative-path-source, json-natural-datatypes] | 97/117 | 45/76 | 14/73 | 5/22 | 0/35 | 2/18 | 10/41 | 173 | — | — | — |
| morph-kgc | patched-3 | Morph-KGC 2.10.0 [patches: main 979ade7, relative-path-source, json-natural-datatypes, base-iri] | 103/117 | 52/76 | 14/73 | 5/22 | 0/35 | 2/18 | 10/41 | 186 | — | — | — |
| morph-kgc | patched-4 | Morph-KGC 2.10.0 [patches: main 979ade7, relative-path-source, json-natural-datatypes, base-iri, fno-parameter-predicates] | 103/117 | 52/76 | 14/73 | 12/22 | 0/35 | 2/18 | 10/41 | 193 | — | — | — |
| morph-kgc | patched-7 | Morph-KGC 2.10.0 [patches: main 979ade7, relative-path-source, json-natural-datatypes, base-iri, fno-parameter-predicates, json-bracket-references, uri-term-type, constant-literal-annotations] | 103/117 | 58/76 | 14/73 | 12/22 | 0/35 | 2/18 | 10/41 | 199 | — | — | — |
| morph-kgc | patched | Morph-KGC 2.10.0 [patches: main 979ade7, Read RML-IO source descriptions (rml:RelativePathSource, Natural datatype of JSON integers (RML-Core), Resolve relative IRIs against a base IRI (base_iri, Accept the fno:Parameter of GREL parameters, Read JSONPath references in bracket notation ($['Country, Accept rml:URI as a term type (RML-Core), Keep the datatype and language tag of constant literals, Support rml:childMap and rml:parentMap in join conditions, Remove a self join only when one of its subjects depends on] | 103/117 | 70/85 | 14/76 | 12/22 | 0/35 | 2/18 | 10/41 | 211 | 29/60 | 29/60 | 29/60 |
| morph-kgc | released | Morph-KGC 2.10.0 | 97/117 | 19/85 | 2/76 | 5/22 | 0/35 | 2/18 | 10/41 | 135 | 30/60 | 29/60 | 29/60 |
| rmlmapper | patched-1 | RMLMapper development-86e961d7+patched [patches: natural-datatypes-json] | 117/117 | 59/76 | 51/73 | 6/22 | 0/35 | 0/18 | 10/41 | 243 | — | — | — |
| rmlmapper | patched-2 | RMLMapper development-86e961d7+patched [patches: natural-datatypes-json, json-bracket-references] | 117/117 | 62/76 | 51/73 | 6/22 | 0/35 | 0/18 | 10/41 | 246 | — | — | — |
| rmlmapper | patched-3 | RMLMapper development-86e961d7+patched [patches: natural-datatypes-json, json-bracket-references, target-compression] | 117/117 | 62/76 | 52/73 | 6/22 | 0/35 | 0/18 | 10/41 | 247 | — | — | — |
| rmlmapper | patched | RMLMapper development-86e961d7+patched [patches: Natural datatypes for JSON values in RML-Core mappings, Read JSONPath references in bracket notation ($['Country, Read the compression of a logical target on its target, Support rml:childMap and rml:parentMap in join conditions, Self-join elimination: read the child subject map from the] | 117/117 | 75/85 | 54/76 | 6/22 | 0/35 | 0/18 | 10/41 | 262 | 54/60 | 55/60 | 56/60 |
| rmlmapper | released | RMLMapper 8.1.0 | 117/117 | 50/85 | 18/76 | 6/22 | 0/35 | 0/18 | 10/41 | 201 | 54/60 | 55/60 | 56/60 |
| rmlstreamer | patched | RMLStreamer 2.5.0+patched [patches: Graphs of a predicate-object map: those of the subject map]; RMLStreamer 2.5.0+patched [patches: graph-map-union] | 117/117 | — | 0/1 | — | — | — | — | 117 | 12/60 | 10/60 | 10/60 |
| rmlstreamer | released | RMLStreamer 2.5.0 | 114/117 | 19/85 | 3/76 | 6/22 | 0/35 | 2/18 | 10/41 | 154 | 12/60 | 10/60 | 10/60 |
| rocketrml | patched-1 | RocketRML 3.0.0+patched [patches: join-empty-values] | 93/117 | 15/76 | 2/73 | 5/22 | 0/35 | 2/18 | 10/41 | 127 | — | — | — |
| rocketrml | patched-2 | RocketRML 3.0.0+patched [patches: join-empty-values, join-duplicates] | 93/117 | 15/76 | 2/73 | 5/22 | 0/35 | 2/18 | 10/41 | 127 | — | — | — |
| rocketrml | patched-3 | RocketRML 3.0.0+patched [patches: join-empty-values, join-duplicates, double-lexical-form] | 93/117 | 15/76 | 2/73 | 5/22 | 0/35 | 2/18 | 10/41 | 127 | — | — | — |
| rocketrml | patched | RocketRML 3.0.0+patched [patches: Join conditions: an empty value joins nothing, Join each subject once per child value, Keep the lexical form of xsd:double values, Write N-Quads a chunk of lines at a time, Support graph maps (rr:graphMap, rr:graph), Several classes of a subject map are classes, not a]; RocketRML 3.0.0+patched [patches: join-empty-values, join-duplicates, double-lexical-form, stream-nquads, graph-maps, multiple-classes] | 114/117 | 18/85 | 3/76 | 5/22 | 0/35 | 2/18 | 10/41 | 152 | 10/60 | 10/60 | 10/60 |
| rocketrml | released | RocketRML 3.0.0 | 93/117 | 18/85 | 3/76 | 5/22 | 0/35 | 2/18 | 10/41 | 131 | 10/60 | 10/60 | 10/60 |
| rpt | patched-3 | RPT 2.0.0-rc7+patched [patches: blank-node-sources, language-map, uri-term-type] | 91/117 | 51/76 | 15/73 | 5/22 | 0/35 | 2/18 | 10/41 | 174 | — | — | — |
| rpt | patched | RPT 2.0.0-rc8+patched [patches: Read RML-IO source descriptions from queries parsed from, Support rml:languageMap (RML-Core), Accept rml:URI as a term type (RML-Core), Support rml:childMap and rml:parentMap in join conditions] | 91/117 | 62/85 | 15/76 | 5/22 | 0/35 | 2/18 | 10/41 | 185 | 10/60 | 10/60 | 10/60 |
| rpt | released | RPT 2.0.0-rc8 | 91/117 | 19/85 | 6/76 | 5/22 | 0/35 | 2/18 | 10/41 | 133 | 10/60 | 10/60 | 10/60 |
| sdm-rdfizer | patched-2 | SDM-RDFizer 4.7.5.15.4.1 [patches: base-iri, join-term-maps] | 76/117 | 71/76 | 64/73 | 17/22 | 34/35 | 18/18 | 39/41 | 319 | — | — | — |
| sdm-rdfizer | patched-3 | SDM-RDFizer 4.7.5.15.4.1 [patches: base-iri, join-term-maps, postgres-port] | 76/117 | 71/76 | 65/73 | 17/22 | 34/35 | 18/18 | 39/41 | 320 | — | — | — |
| sdm-rdfizer | patched-5 | SDM-RDFizer 4.7.5.15.4.1 [patches: base-iri, join-term-maps, postgres-port, natural-datatypes, language-map-reference] | 88/117 | 72/76 | 67/73 | 17/22 | 34/35 | 18/18 | 39/41 | 335 | 30/60 | 32/60 | 15/60 |
| sdm-rdfizer | patched | SDM-RDFizer 4.7.5.15.4.1 [patches: Add a base_iri option for the relative IRIs of a mapping, Fix join conditions with template or constant child and, Connect to PostgreSQL on the port of the configuration, Natural datatypes for JSON values of RML-Core mappings, Language maps: the language tag without quotes, Reference-valued IRI term maps: the value as is, not, Remove a self join only when one of its subjects depends on] | 88/117 | 74/85 | 68/76 | 17/22 | 34/35 | 18/18 | 39/41 | 338 | 30/60 | 32/60 | 15/60 |
| sdm-rdfizer | pr-graph-lookup-rdfjson | SDM-RDFizer 4.7.5.15.4.1 [patches: upstream master f732b24 + pr-graph-lookup-rdfjson] | 89/117 | 72/76 | 71/73 | 21/22 | 34/35 | 18/18 | 41/41 | 346 | — | — | — |
| sdm-rdfizer | released | SDM-RDFizer 4.7.5.15.4.1 | 76/117 | 65/85 | 66/76 | 17/22 | 34/35 | 18/18 | 39/41 | 315 | 30/60 | 32/60 | 15/60 |
| sdm-rdfizer | upstream-1785c87-empty-iterator | SDM-RDFizer 4.7.5.15.4.1 [patches: upstream master 1785c87, empty iterator not parsed] | 89/117 | 74/76 | 71/73 | 21/22 | 34/35 | 18/18 | 41/41 | 348 | — | — | — |
| sdm-rdfizer | upstream-1785c87 | SDM-RDFizer 4.7.5.15.4.1 [patches: upstream master 1785c87] | 65/117 | 16/76 | 15/73 | 21/22 | 2/35 | 18/18 | 41/41 | 178 | — | — | — |
| sdm-rdfizer | upstream-2d0adf5 | SDM-RDFizer 4.7.5.15.4.1 [patches: upstream master 2d0adf5] | 63/117 | 19/76 | 15/73 | 21/22 | 4/35 | 16/18 | 39/41 | 177 | — | — | — |
| sdm-rdfizer | upstream-32da9b8 | SDM-RDFizer 4.7.5.15.4.1 [patches: upstream master 32da9b8] | 89/117 | 72/76 | 70/73 | 21/22 | 6/35 | 18/18 | 41/41 | 317 | — | — | — |
| sdm-rdfizer | upstream-3a0300a | SDM-RDFizer 4.7.5.15.4.1 [patches: upstream master 3a0300a] | 30/117 | 17/76 | 2/73 | 7/22 | 4/35 | 2/18 | 10/41 | 72 | — | — | — |
| sdm-rdfizer | upstream-f732b24 | SDM-RDFizer 4.7.5.15.4.1 [patches: upstream master f732b24] | 18/117 | 15/76 | 2/73 | 5/22 | 0/35 | 2/18 | 10/41 | 52 | — | — | — |