# RML engines on the new and changed cases of the latest RML test suites (2026-12-16)

The RML engines of `harness.conformance` (mode `rml`), run on the test cases that are new or
changed between the suite commits pinned in `versions.env` (those of `results/conformance.csv`)
and the heads of the W3C KG-Construct CG repositories used by the CI run of 2026-12-16. Not
the published results: `results/conformance.csv` and `versions.env` are unchanged.

## Suite commits

| suite | pinned (`versions.env`) | latest (`build/third_party-2026-12-16`) | test cases changed |
|---|---|---|---|
| rml-test-cases | 803dd3e | 803dd3e | none |
| rml-core | 82ab28d | de2b55d (2026-12-15) | 9 new, 2 changed (76 -> 85 cases) |
| rml-io | 0cb26a2 | ba6bf34 (2026-12-14) | 3 new, 2 changed (73 -> 76 cases) |
| rml-fnml | f573f79 | 93651ef (2026-12-14) | none (specification, `functions/rml-fn.ttl` added) |
| rml-cc | d97fddf | 3490d90 (2026-11-30) | none (CI workflow only) |
| rml-star | 9517932 | 7f76742 (2026-11-27) | 6 changed (input files) |
| rml-lv | 94beb94 | 1c5ee80 (2026-11-30) | none (CI workflow only) |

No case was removed. Method: `git diff --name-status <pinned> HEAD` in each clone, and a
row-by-row comparison of `test-cases/metadata.csv`. In rml-io, the `specification` column of all
73 earlier rows changed (`https://w3id.org/rml/io/spec` -> `rml-io`): the harness does not read
that column, so those rows were not re-run.

## New and changed cases

rml-core (new):

- **RMLTC0012g-JSON**: one blank-node subject map without expression, shared by two triples maps; in the expected output, each triples map has blank nodes of its own.
- **RMLTC0027d-JSON**: an IRI template with the default term type percent-encodes reserved characters (`Line:42/A` -> `Line%3A42%2FA`).
- **RMLTC0032a**: a triples map with constant term maps only, without a logical source; one triple expected.
- **RMLTC0032b**: no logical source, with a template subject map (constant template): an error is expected.
- **RMLTC0032c**: no logical source, with references: an error is expected.
- **RMLTC0032d**: no logical source, blank-node subject map without expression: one triple with a blank node.
- **RMLTC0033a-JSON**: a join of a logical source with itself; each iteration is joined with every iteration of the same value, not only with itself.
- **RMLTC0034d-JSON**: the parent subject map is a blank node without expression; the object of the join is the same blank node as the parent's subject.
- **RMLTC0035a-JSON**: a graph map with term type `rml:BlankNode`; the named graphs are blank nodes.

rml-core (changed):

- **RMLTC0027b-JSON**: `rml:UnsafeIRI` with values that contain a space; it was a valid case with IRIs containing spaces, it is now an error case (the IRI is not valid).
- **RMLTC0027c-JSON**: four more input values (`Périgord`, `São Paulo`, `Ærøskøbing`, `東京`); in the expected IRI-safe form, non-ASCII characters stay as they are and only the space is percent-encoded.

rml-io (new):

- **RMLSTC0004d**: an empty CSV value is a value: for an empty `id`, the expected IRI of `http://example.com/{id}` is `<http://example.com/>`.
- **RMLTTC0003b**: the triples of a join are not exported to the logical target of the parent subject map (join triple in the default output, the parent's class triple in `dump1.nq`).
- **RMLTTC0004h**: a quad in a named graph written to an N-Triples target is an error.

rml-io (changed):

- **RMLSTC0003** (SPARQL results CSV source): the ages in the expected output are now plain literals instead of `xsd:integer`, but the new `default.nq` lacks the final ` .` on these five lines: it is not valid N-Quads.
- **RMLSTC0006a** (D2RQ database source): the input is now `resource.sql` for MySQL (`USE test;`) and the mapping names the MySQL JDBC driver, instead of `Friends.csv` and placeholders.

rml-star (changed):

- **RMLSTARTC002b** to **RMLSTARTC007b**: the Markdown caption `**Input 1**` removed from the first line of `data2.csv` (kg-construct/rml-star#38). The harness already removed that caption for every engine (`prepare_inputs`), so the engines read the same input as before.

## Results: released engines

`conformance.csv` in this directory, 22 cases x 14 engines (those of `results/conformance.csv`,
same versions). Status under the published rule (an empty output counts as an error raised).

Marks (the CSV keeps the plain PASS/FAIL of the harness):

- `PASS°`: error case, passed only because the engine wrote an empty default output; no error raised.
- `PASS*`: error case, passed with an error that has nothing to do with the tested condition: the
  same error as on the valid cases of the suite (unsupported source description, unsupported
  term type, a triples map without logical source refused even when valid, a crash).
- `FAIL‡`: RMLSTC0003, output equal to the expected one once its missing ` .` are restored; the
  harness fails on the malformed expected file.

RMLSTC0006a and RMLTC0035a-JSON were run again with the harness of kgc-bench 8dce07d, which
compares blank-node graph names up to renaming and loads RMLSTC0006a into MySQL (the database
named by `d2rq:jdbcDriver`, `USE` lines dropped); the other 20 cases with d5b3777.

| case | rpt | morph-kgc | rmlmapper | rmlmapper-rmlviewer | sdm-rdfizer | rocketrml | flexrml | burp | rmlstreamer | carml | carml-reactive | mappingweaver | mappingweaver-rmlviewer | typhon |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| RMLTC0012g-JSON | FAIL | FAIL | PASS | PASS | PASS | FAIL | PASS | PASS | FAIL | PASS | PASS | FAIL | FAIL | FAIL |
| RMLTC0027b-JSON | PASS* | PASS* | FAIL | FAIL | FAIL | PASS* | FAIL | FAIL | PASS° | FAIL | FAIL | FAIL | FAIL | PASS* |
| RMLTC0027c-JSON | FAIL | FAIL | FAIL | FAIL | PASS | FAIL | PASS | PASS | FAIL | PASS | PASS | FAIL | FAIL | FAIL |
| RMLTC0027d-JSON | FAIL | FAIL | PASS | PASS | FAIL | FAIL | PASS | PASS | FAIL | PASS | PASS | PASS | PASS | FAIL |
| RMLTC0032a | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | PASS | PASS | FAIL | FAIL | FAIL |
| RMLTC0032b | PASS* | PASS* | PASS* | PASS* | PASS° | PASS° | PASS* | PASS* | PASS° | PASS | PASS | PASS* | PASS* | PASS* |
| RMLTC0032c | PASS* | PASS* | PASS* | PASS* | PASS° | PASS° | PASS* | PASS* | PASS° | PASS | PASS | PASS* | PASS* | PASS* |
| RMLTC0032d | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | PASS | PASS | FAIL | FAIL | FAIL |
| RMLTC0033a-JSON | FAIL | FAIL | PASS | PASS | FAIL | FAIL | PASS | PASS | FAIL | PASS | PASS | PASS | PASS | PASS |
| RMLTC0034d-JSON | FAIL | FAIL | PASS | PASS | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL |
| RMLTC0035a-JSON | FAIL | FAIL | PASS | PASS | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | PASS | PASS | FAIL |
| RMLSTC0003 | FAIL | FAIL | FAIL | FAIL | FAIL‡ | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL‡ |
| RMLSTC0004d | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | PASS | FAIL | PASS | PASS | FAIL | FAIL | FAIL |
| RMLSTC0006a | FAIL | FAIL | PASS | PASS | PASS | FAIL | FAIL | PASS | FAIL | FAIL | FAIL | FAIL | FAIL | PASS |
| RMLTTC0003b | FAIL | FAIL | PASS | PASS | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL |
| RMLTTC0004h | PASS* | FAIL | PASS° | PASS° | PASS* | PASS* | FAIL | PASS° | PASS° | PASS° | PASS° | FAIL | FAIL | FAIL |
| RMLSTARTC002b | FAIL | FAIL | FAIL | FAIL | PASS | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL |
| RMLSTARTC003b | FAIL | FAIL | FAIL | FAIL | PASS | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL |
| RMLSTARTC004b | FAIL | FAIL | FAIL | FAIL | PASS | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL |
| RMLSTARTC005b | FAIL | FAIL | FAIL | FAIL | PASS | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL |
| RMLSTARTC006b | FAIL | FAIL | FAIL | FAIL | PASS | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL |
| RMLSTARTC007b | FAIL | FAIL | FAIL | FAIL | PASS | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL |

Plain passes on the 22 cases (no mark): SDM-RDFizer 9 (6 of them the unchanged rml-star cases),
CARML and CARML-reactive 9, RMLMapper (with or without RMLViewer) 7, BURP 6, MappingWeaver-java 3,
FlexRML 4, Typhon-RML 2, RPT, Morph-KGC, RocketRML and RMLStreamer 0.

### Causes of the failures

Failures that hold for every case of the CG suites, already in `results/conformance.csv`:
RocketRML 3.0.0 does not read `rml:RelativePathSource` (`The "path" argument must be of type
string`); RMLStreamer 2.5.0 does not read the CG vocabulary (empty output); RPT 2.0.0-rc8 does not
read the RML-IO source descriptions (`Unsupported logical source`); Morph-KGC 2.10.0 does not
read `rml:RelativePathSource` (`FileNotFoundError`). Their cells below are not repeated.

- **RMLTC0012g-JSON**: RPT, `StackOverflowError` (engine bug on a subject map shared by two triples maps); Morph-KGC, `KeyError: 'object_map'`; MappingWeaver-java, one blank node `_:Blank1` for every iteration of both triples maps (engine bug); Typhon-RML, timeout (120 s).
- **RMLTC0027b-JSON** (suite change the engines predate): RMLMapper, SDM-RDFizer, FlexRML, BURP, CARML, MappingWeaver-java raise no error (they write the IRIs with a space, or percent-encode them). RPT, Morph-KGC, Typhon-RML raise an error because they do not support `rml:UnsafeIRI` at all (same error as on the pinned, valid version of the case).
- **RMLTC0027c-JSON**: RMLMapper, MappingWeaver-java, Typhon-RML percent-encode non-ASCII characters (URI-safe instead of IRI-safe): engine bug, already failing at the pinned commit.
- **RMLTC0027d-JSON**: SDM-RDFizer leaves `:` unencoded, Typhon-RML leaves `/` unencoded (engine bugs).
- **RMLTC0032a, RMLTC0032d** (feature new in RML-Core, not supported): RPT (`No rml models detected`), Morph-KGC (`KeyError`), RMLMapper (`Failed to make mapping file conformant`), FlexRML (`No logical source found`), BURP and Typhon-RML (SHACL validation of the mapping), MappingWeaver-java (Rust panic) refuse a triples map without a logical source; SDM-RDFizer, RocketRML, RMLStreamer write nothing.
- **RMLTC0032b, RMLTC0032c**: only CARML raises the intended error ("A triples map without a logical source must only have constant-valued term maps"); the other engines refuse every triples map without a logical source, valid or not (same error as on RMLTC0032a) or write nothing.
- **RMLTC0033a-JSON**: SDM-RDFizer, `KeyError` on the self join (engine bug); RPT, `Failed to process argument #1: queries.rq` (engine bug in its translation).
- **RMLTC0034d-JSON**: BURP, CARML, CARML-reactive give the object of the join a blank node other than the parent's subject (engine bug); FlexRML writes a relative IRI as object instead of the blank node (output does not parse); MappingWeaver-java writes no join triple; SDM-RDFizer `KeyError`, Morph-KGC `IndexError`, RPT `StackOverflowError`; Typhon-RML timeout (120 s).
- **RMLTC0035a-JSON**: RMLMapper and MappingWeaver-java pass. Morph-KGC refuses `rml:BlankNode` as graph term type; BURP writes the triples in the default graph; Typhon-RML writes IRIs (`<http://example.com/base/graph1>`) as graph names; SDM-RDFizer writes `<graph1>` (relative IRI, output does not parse); FlexRML and CARML exit with an error (not supported).
- **RMLSTC0003**: no engine can pass, the expected file is malformed (suite bug). SDM-RDFizer and Typhon-RML give the new expected triples (`FAIL‡`); BURP gives the former `xsd:integer` literals (it predates the change; PASS at the pinned commit); RMLMapper, FlexRML, CARML, RPT, Morph-KGC, RocketRML do not support `formats:SPARQL_Results_CSV`; MappingWeaver-java writes nothing.
- **RMLSTC0004d** (suite change the engines predate): RPT, RMLMapper, SDM-RDFizer, FlexRML, MappingWeaver-java, Typhon-RML take the empty CSV value as NULL and skip the row; only BURP and CARML give `<http://example.com/>`.
- **RMLSTC0006a** (MySQL): BURP, RMLMapper (with and without RMLViewer), SDM-RDFizer, Typhon-RML pass, as on PostgreSQL at the pinned commit. CARML (`java.sql.SQLException: Invalid Input Error: Unrecognized configuration parameter ""`) and CARML-reactive now fail on MySQL; FlexRML (`No logical source path found`), RocketRML (`SQL2008Table not supported`), MappingWeaver-java (Rust panic), RPT fail; Morph-KGC and RMLStreamer write nothing.
- **RMLTTC0003b**: BURP and CARML export the join triple to the parent's target `dump1.nq` (the default output is empty); FlexRML, MappingWeaver-java, Typhon-RML also write the parent's class triple to the default output; SDM-RDFizer writes no join triple. Only RMLMapper passes.
- **RMLTTC0004h**: no engine raises the intended error. BURP writes the quad into `dump1.nt`; CARML, RMLMapper drop the graph name; Morph-KGC, FlexRML, MappingWeaver-java, Typhon-RML raise no error; SDM-RDFizer crashes (`AttributeError`).
- **RMLSTARTC002b-007b**: the same statuses as at the pinned commit, case by case (RML-star supported by SDM-RDFizer only among these engines).

Changes from `results/conformance.csv` on the 13 changed cases: RMLTC0027b-JSON (PASS -> FAIL for
BURP, CARML, CARML-reactive, FlexRML, SDM-RDFizer; FAIL -> PASS* or PASS° for RPT, Morph-KGC,
RocketRML, RMLStreamer, Typhon-RML), RMLSTC0003 (BURP PASS -> FAIL), RMLSTC0006a (CARML PASS -> FAIL
on MySQL).
The other changed cases keep their statuses.

## Results: engines with the proposed patches

`patched/<engine>/conformance.csv`, the variants of README section 4b of `REPRODUCE.md`
(`scripts/patches/build.sh`, all the patches now in `scripts/patches/<engine>/`, so Morph-KGC
with 9 patches, SDM-RDFizer 7, RMLMapper 5: one more than the published `results/patched/`
rows). CARML's patch (FnO functions) is not run: no rml-fnml case changed.

| case | rpt | morph-kgc | rmlmapper | sdm-rdfizer | rocketrml | flexrml | burp | rmlstreamer |
|---|---|---|---|---|---|---|---|---|
| RMLTC0012g-JSON | FAIL | FAIL | PASS | PASS | FAIL | PASS | PASS | - |
| RMLTC0027b-JSON | PASS* | PASS* | FAIL | FAIL | PASS* | FAIL | FAIL | - |
| RMLTC0027c-JSON | FAIL | FAIL | FAIL | PASS | FAIL | PASS | PASS | - |
| RMLTC0027d-JSON | PASS | PASS | PASS | FAIL | FAIL | PASS | PASS | - |
| RMLTC0032a | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | - |
| RMLTC0032b | PASS* | PASS* | PASS* | PASS° | PASS° | PASS* | PASS* | - |
| RMLTC0032c | PASS* | PASS* | PASS* | PASS° | PASS° | PASS* | PASS* | - |
| RMLTC0032d | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | - |
| RMLTC0033a-JSON | FAIL | PASS | PASS | FAIL | FAIL | PASS | PASS | - |
| RMLTC0034d-JSON | FAIL | FAIL | PASS | FAIL | FAIL | FAIL | FAIL | - |
| RMLTC0035a-JSON | PASS | FAIL | PASS | FAIL | FAIL | FAIL | FAIL | - |
| RMLSTC0003 | FAIL | FAIL | FAIL | FAIL‡ | FAIL | FAIL | FAIL | - |
| RMLSTC0004d | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | PASS | - |
| RMLSTC0006a | FAIL | FAIL | PASS | PASS | FAIL | FAIL | PASS | FAIL |
| RMLTTC0003b | FAIL | FAIL | PASS | FAIL | FAIL | FAIL | FAIL | - |
| RMLTTC0004h | FAIL | FAIL | PASS° | PASS* | PASS* | FAIL | PASS° | - |
| RMLSTARTC002b | FAIL | FAIL | FAIL | PASS | FAIL | FAIL | FAIL | - |
| RMLSTARTC003b | FAIL | FAIL | FAIL | PASS | FAIL | FAIL | FAIL | - |
| RMLSTARTC004b | FAIL | FAIL | FAIL | PASS | FAIL | FAIL | FAIL | - |
| RMLSTARTC005b | FAIL | FAIL | FAIL | PASS | FAIL | FAIL | FAIL | - |
| RMLSTARTC006b | FAIL | FAIL | FAIL | PASS | FAIL | FAIL | FAIL | - |
| RMLSTARTC007b | FAIL | FAIL | FAIL | PASS | FAIL | FAIL | FAIL | - |

Differences from the released engines: Morph-KGC (patches on main 979ade7) passes
RMLTC0027d-JSON and RMLTC0033a-JSON (the latter by its ninth patch, self-join-subjects); RPT passes
RMLTC0027d-JSON and RMLTC0035a-JSON, and on RMLTTC0004h now reads the source and raises no error
(FAIL instead of PASS*). The other patched variants have the statuses of their releases on these
cases. Morph-KGC, SDM-RDFizer and RMLMapper: rows of their full runs on the suites of 2026-12-16
(`../table1/patched-current-sets/`); RMLSTC0006a and RMLTC0035a-JSON of every variant with the
harness 8dce07d.

## Commands

From `kgc-bench/`, in the venv `~/.venvs/kgc-bench`, each through the queue
(`pilotage/bin/capped.sh <agent> 24G ...`), with

```sh
export KGC_BENCH_THIRD_PARTY=$PWD/build/third_party-2026-12-16
export KGC_BENCH_RESULTS=$PWD/results/latest-suites-2026-12-16/rml-engines   # patched: .../patched/<engine>
CASES="RMLTC0012g-JSON RMLTC0027b-JSON RMLTC0027c-JSON RMLTC0027d-JSON RMLTC0032a RMLTC0032b
  RMLTC0032c RMLTC0032d RMLTC0033a-JSON RMLTC0034d-JSON RMLTC0035a-JSON RMLSTC0003 RMLSTC0004d
  RMLSTC0006a RMLTTC0003b RMLTTC0004h RMLSTARTC002b RMLSTARTC003b RMLSTARTC004b RMLSTARTC005b
  RMLSTARTC006b RMLSTARTC007b"
python -m harness.conformance --suites rml-core rml-io rml-star --modes rml --jobs 2 --update \
  --engines rpt morph-kgc rmlmapper sdm-rdfizer rocketrml flexrml burp rmlstreamer carml \
            carml-reactive mappingweaver mappingweaver-rmlviewer typhon rmlmapper-rmlviewer \
  --only $CASES
# patched, one engine at a time (rpt and flexrml: the builds already in engines/)
eval "$(scripts/patches/build.sh <engine>)"
KGC_BENCH_RESULTS=$PWD/results/latest-suites-2026-12-16/rml-engines/patched/<engine> \
  python -m harness.conformance --suites rml-core rml-io rml-star --modes rml --jobs 2 --update \
  --engines <engine> --only $CASES
```

Run on 2026-12-16, harness at kgc-bench d5b3777.
