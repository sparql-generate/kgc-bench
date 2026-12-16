# SPARQL-Generate on the new and changed cases of the RML test suites of 2026-12-16

Engines: SPARQL-Generate 2.6.4 (`sg-java`, release jar) and pysparql-generate 0.4.5
(`pysparql-generate`, export `ab9731b8b9`, interpreter `~/.venvs/pysg`), both in mode
`translated`: the RML mapping is translated by rml-to-sparql-generate, then the
generated GENERATE query is run.

Translator: release 0.5.4 (`d81cdee`); the run used a worktree at `d0c80c5` (master),
whose translator files are those of `d81cdee` (master only adds the CI files). The fixes
are on the local branch `latest-suites-2026-12`, commit `c663ec9`, in the worktree
`/mnt/nvme0/dev/github.com/sparql-generate/rml-to-sparql-generate-latest-suites`. They were
merged into master and released as rml-to-sparql-generate 0.5.5 on 2026-12-16
(DOI 10.5281/zenodo.25261999); `results/translator-0.5.5/` has its conformance on the pinned and
the latest suites. The raw outputs of these runs are not in the repository.

## 1. What changed in the suites

Pinned commits (`versions.env`) against `build/third_party-2026-12-16`. The cases were
compared by `metadata.csv` row (by ID; the `specification` column is ignored, since rml-io
changed it from a URL to `rml-io` on every row and reordered the file) and by the files of
each case directory (`scripts/casediff.py`).

| Suite | Pinned → latest | Cases | New | Changed | Removed |
|---|---|---|---|---|---|
| rml-core | 82ab28d → de2b55d | 76 → 85 | RMLTC0012g-JSON, 0027d-JSON, 0032a, 0032b, 0032c, 0032d, 0033a-JSON, 0034d-JSON, 0035a-JSON | RMLTC0027b-JSON (an error is now expected, output.nq removed), 0027c-JSON (non-ASCII values, input and output) | none |
| rml-io | 0cb26a2 → ba6bf34 | 73 → 76 | RMLSTC0004d, RMLTTC0003b, RMLTTC0004h | RMLSTC0003 (default.nq), RMLSTC0006a (MySQL `resource.sql` instead of Friends.csv; the mapping names the MySQL driver, user root) | none |
| rml-star | 9517932 → 7f76742 | 18 → 18 | none | RMLSTARTC002b to 007b (the `**Input 1**` line removed from data2.csv) | none |
| rml-fnml, rml-cc, rml-lv | f573f79 → 93651ef, d97fddf → 3490d90, 94beb94 → 1c5ee80 | 22, 35, 41 | none | none (no file of `test-cases/` changed) | none |
| rml-test-cases | 803dd3e (no change) | 117 | | | |

The rml-core specification changed with these cases (spec/section/*.md, shapes): a triples map
without logical source has one logical iteration (mapping.md, output.md); a blank node without
expression is fresh per logical iteration (output.md, term generation rule 4); a graph map MAY
generate a blank node (termmap.md, output.md); `rml:joinCondition` is optional on a referencing
object map (joinconditions.md).

## 2. Statuses

Run with `KGC_BENCH_THIRD_PARTY=build/third_party-2026-12-16`, `--modes translated --engines
sg-java pysparql-generate --only <the 22 cases>` (`scripts/latest.sh`), each run through
`pilotage/bin/capped.sh`.

- **0.5.4**: the released translator, `conformance.csv` (this directory).
- **branch**: commit `c663ec9`, `branch-latest-suites-2026-12/conformance.csv`.
- **branch + harness patch**: the same, with the proposed change of kgc-bench
  (`kgc-bench-harness.patch`, not applied to kgc-bench), `branch-with-harness-patch/conformance.csv`.

The two engines give the same status on every case, in every run.

| Suite | Case | 0.5.4 (sg-java, pysg) | branch (sg-java, pysg) | branch + harness patch | Cause of the failure | Where |
|---|---|---|---|---|---|---|
| rml-core | RMLTC0012g-JSON | PASS, PASS | PASS, PASS | | | |
| rml-core | RMLTC0027b-JSON | FAIL, FAIL | PASS, PASS | | `rml:UnsafeIRI` translated with `fun:unsafeIRI`, which writes the IRI unchecked; no error raised | translator |
| rml-core | RMLTC0027c-JSON | PASS, PASS | PASS, PASS | | | |
| rml-core | RMLTC0027d-JSON | PASS, PASS | PASS, PASS | | | |
| rml-core | RMLTC0032a | FAIL, FAIL | PASS, PASS | | constant object with a language map: language tag lost (dialect misread, constant not tagged) | translator; test case against the text of the spec |
| rml-core | RMLTC0032b (error) | PASS, PASS | PASS, PASS | | | |
| rml-core | RMLTC0032c (error) | PASS, PASS | PASS, PASS | | | |
| rml-core | RMLTC0032d | FAIL, FAIL | PASS, PASS | | as 0032a | translator; test case against the text of the spec |
| rml-core | RMLTC0033a-JSON | PASS, PASS | PASS, PASS | | | |
| rml-core | RMLTC0034d-JSON | FAIL, FAIL | PASS, PASS | | join whose parent subject is a blank node without expression: no join triple | translator |
| rml-core | RMLTC0035a-JSON | FAIL, FAIL | FAIL, FAIL | PASS, PASS | blank node graph map rejected by the translator; then the harness cannot compare blank node graph names | translator, then kgc-bench |
| rml-io | RMLSTC0003 | FAIL, FAIL | FAIL, FAIL | FAIL, FAIL | expected `default.nq` is not valid N-Quads; against a corrected copy, both outputs are isomorphic | test case |
| rml-io | RMLSTC0004d | PASS, PASS | PASS, PASS | | | |
| rml-io | RMLSTC0006a | FAIL, FAIL | FAIL, FAIL | PASS, PASS | kgc-bench loads the MySQL script into PostgreSQL | kgc-bench |
| rml-io | RMLTTC0003b | PASS, PASS | PASS, PASS | | | |
| rml-io | RMLTTC0004h (error) | PASS, PASS | PASS, PASS | | | |
| rml-star | RMLSTARTC002b to 007b (6 cases) | PASS, PASS | PASS, PASS | | | |

Summary: with 0.5.4, 15 of the 22 cases pass with each engine; on the branch, 19; with the
harness patch too, 21 (RMLSTC0003 remains, a defect of the case).

The CI run of the translator on the latest suites (run 49676836858, workflow_dispatch,
`suites: latest`, sg-java, translator `d81cdee`, the same suite commits) gives the same
statuses as the 0.5.4 column for sg-java: rml-core 80/85 (fails 0027b, 0032a, 0032d,
0034d, 0035a), rml-io 74/76 (fails RMLSTC0003, RMLSTC0006a), every other suite as pinned.

## 3. Causes and fixes

### RMLTC0027b-JSON: an invalid IRI from an `rml:UnsafeIRI` template (translator)

Mapping: subject map `rml:template "http://example.com/Person/{$.Name}"; rml:termType
rml:UnsafeIRI`, values `Bob/Charles`, `Emily Smith`, `Zoë Krüger`. From d5939a0, an error
is expected (metadata `error=true`, no output). Spec, output.md, term generation rule 2:
for `rml:IRI` or `rml:UnsafeIRI`, if the value (or the base IRI and the value) is not a valid
absolute IRI, "raise a data error". `UnsafeIRI` differs from `IRI` only in the template
values not being percent-encoded.

Generated query (0.5.4): `BIND(fun:unsafeIRI(STR(?l_s)) AS ?s)`, which builds the IRI
without any check; output: three triples, among them `<http://example.com/Person/Emily Smith>`.

Fix (`templates/termMap.rqg`): the string of an `UnsafeIRI`/`UnsafeURI` term map is built
with `IRI(...)`, and in RML-Core an unbound result raises the data error, as for the value
of a reference of term type IRI (RMLTC0019b):
`COALESCE(IRI(STR(?l_s)), IF(BOUND(?l_s), RAISE("RML data error: the value of the term map is not a valid IRI", ?l_s), ?none))`.
Both engines leave `IRI("http://example.com/Person/Emily Smith")` unbound and accept
`IRI("http://example.com/Person/Zoë")` (`scripts/engine-probes/q1.rqg`, q3.rqg: RAISE
stops both). Not done: `rml:UnsafeURI` with a non-ASCII value (a valid IRI, not a valid
URI) still gives an IRI; no case covers it.

At the pinned commit 82ab28d, the expected output of 0027b has the IRIs with spaces: the
branch fails that case there (see section 4).

### RMLTC0032a, RMLTC0032d: a constant with a language map, without logical source (translator; test case against the spec text)

Mapping: no logical source; subject `rml:constant <http://example.com/Gaston>` (0032a) or
`rml:termType rml:BlankNode` (0032d); object map `rml:constant "Gaston Lagaffe";
rml:languageMap [ rml:constant "fr-BE" ]`. Expected: `"Gaston Lagaffe"@fr-BE`. Output of
both engines (0.5.4): `"Gaston Lagaffe"`, without the tag. Generated query:
`BIND("Gaston Lagaffe" AS ?o) BIND("fr-BE" AS ?olang)`: the language is bound and never used.

Two causes in the translator:

1. `rml2sparql-generate.rqg` reads a mapping as RML-Core only when it has an
   `rml:logicalSource` in the RML-Core namespace; a mapping without logical source was read
   as RML 1.x. Fix: RML-Core when the mapping has RML-Core logical sources, subject maps or
   `rml:subject`.
2. `templates/termMap.rqg` writes a constant-valued term map as its constant, whatever its
   language map. Fix: in RML-Core, a constant simple literal of an object map with a language
   map (or `rml:language`) is written `STRLANG(STR("..."), ?olang)`, after the language map is
   bound.

The expected output and the text of the specification differ: by output.md, "If the term
map is a constant-valued term map, then the generated RDF term is the term map's constant
value", and by termmap.md, constant-valued term maps have no term type, so they are not
language-taggable term maps; but "Default Term Types" makes an object map with a language map
`rml:Literal`. The fix follows the test cases. Draft issue for kg-construct/rml-core:
`drafts/issue-rml-core-RMLTC0032.md`.

### RMLTC0034d-JSON: a join whose parent subject is a blank node without expression (translator)

Mapping: child `TriplesMapC` (student.json), object `rml:parentTriplesMap <TriplesMapP>` with
`rml:joinCondition [ rml:child "$.pid"; rml:parent "$.pid" ]`; parent subject map
`rml:termType rml:BlankNode` without expression. Expected: the object of `ex:ref` is the
blank node of the parent's subject (`_:b ex:name "a"` and `<c/9> ex:ref _:b`). Output of both
engines (0.5.4): the `ex:name` triple only.

Generated query: the parent triples map binds `BIND(BNODE() AS ?bn_s)` once per iteration;
the parent side of the join (`FROM GENERATE`) binds its subject with `BIND(?bn_o AS ?o)`, but
nothing binds `?bn_o` there, so no key triple and no join triple. A `BNODE()` in the join
would not do either: it would be another blank node than the parent's.

Fix (`templates/triplesMap.rqg`, `templates/join.rqg`): for a triples map that is the parent
of a referencing object map and whose subject map is a blank node without expression, the
blank node of an iteration is `fun:bnode(CONCAT("urn:x-rml2sg:iteration:<md5 of the triples
map>:", STR(?ipos)))`, `?ipos` being the position of the iteration given by the iterator
(scopes `tmpos`, `parentpos` of `templates/iteration.rqg`, as for gather maps). The parent
triples map and the parent side of the join then give the same blank node. Limits: not for a
logical view, a database or SPARQL results (no position); for CSV, only when the triples map
and the parent side of the join read a column (`iter:CSV` gives the position after named
columns only). Extra cases (`extra-cases/`, not in the suites): XB034d-CSV and XB034f-XML
(the same join on CSV and XML, two parents with the same key) pass with both engines;
XB034e-CSV (a CSV parent that reads no column of its own) still fails, as before the fix.

### RMLTC0035a-JSON: a blank node as graph name (translator, then kgc-bench)

Mapping: `rml:graphMap [ rml:template "graph{$.id}"; rml:termType rml:BlankNode ]`.
Expected: the four quads in the graphs `_:graph1` and `_:graph2`. Spec at de2b55d
(termmap.md): a graph map "MUST generate an IRI or a blank node", term types `rml:IRI`,
`rml:URI` or `rml:BlankNode`.

0.5.4: the translator writes `#ERROR: a predicate map or graph map does not generate IRIs`
(templates/checks.rqg), and both engines stop. Fix (`templates/checks.rqg`): in RML-Core a
graph map of term type `rml:BlankNode` with an expression is accepted, its term
`fun:bnode(...)` (the term generation of termMap.rqg already handles it); a blank node graph
map without expression (a fresh graph per iteration) is reported as not supported instead
of generating nothing. Both engines write blank node graph names in N-Quads
(`scripts/engine-probes/q2.rqg`), and their outputs have the expected structure.

kgc-bench then reports `different named graphs`: `harness/rdfcompare.datasets_isomorphic`
compares the named graphs by name, and two blank nodes never have the same name. Proposed
change (`kgc-bench-harness.patch`, `rdfcompare.py`): when a graph name is a blank node in
either dataset, the comparison is the isomorphism of one graph where each quad is a blank
node with its subject, predicate, object and graph name (an exact test of dataset
isomorphism, for small outputs). With it, 0035a passes with both engines, and a permuted
assignment of the quads to the two graphs is reported as different.

### RMLSTC0003: invalid expected output (test case)

ba6bf34 (answer to kg-construct/rml-io#182) removes `^^xsd:integer` from the five `foaf:age`
lines of `default.nq`, but the final ` .` too: `<http://example.org/0>
<http://xmlns.com/foaf/0.1/age> "33"`. The file is not valid N-Quads, and kgc-bench stops at
its parsing (`ParserError: Invalid line`), for every engine. Against a copy with ` .` restored
(`drafts/RMLSTC0003-default-fixed.nq`), the outputs of both engines (0.5.4 and branch) are
isomorphic: with the corrected file, the case passes (it failed at the pinned commit, where
the expected output had `xsd:integer`). Draft comment for kg-construct/rml-io#182:
`drafts/issue-rml-io-RMLSTC0003.md`.

### RMLSTC0006a: a MySQL database (kgc-bench)

ba6bf34 replaces Friends.csv by a `resource.sql` for MySQL (`USE test;`, `CREATE TABLE ...`)
and puts `d2rq:jdbcDriver "com.mysql.cj.jdbc.Driver"`, user `root`, empty password in the
mapping. `harness/database.case_kind` gives PostgreSQL to every module case with a
`CONNECTIONDSN` placeholder (kg-construct/rml-io#147), so PostgreSQL receives the script and
rejects `USE test;`. Proposed change (`kgc-bench-harness.patch`, `database.py`): the kind of
database from `d2rq:jdbcDriver` (MySQL, SQL Server; PostgreSQL otherwise), and the `USE`
statements of a `resource.sql` removed, each case having a database of its own. With it, the
case runs on the pinned MySQL container and passes with both engines (the generated query
reads `jdbc:mysql://127.0.0.1:3306/...`).

### Engines

No defect of an engine was found: on every case, the two engines give the same output up to
blank node labels, and the same status. The probes of `scripts/engine-probes/` (IRI with a
space, non-ASCII IRI, `RAISE` in `COALESCE`, blank node graph names in N-Quads) give the same
result on both.

## 4. Regression check on the pinned suites

`scripts/pinned.sh`: `python -m harness.conformance --modes translated --engines sg-java
--jobs 3` with the suites of `versions.env` and `RML2SG_DIR` = the branch, then
`ci/check_conformance.py` against `ci/conformance-baseline.csv` (results in
`pinned-regression/`). 562 cases, the same statuses as the baseline, except one regression:
rml-core RMLTC0027b-JSON, whose expected output at 82ab28d has the IRIs with spaces that
the specification makes an error, and that the CG changed in d5939a0. The commit records it
as FAIL in `ci/conformance-baseline.csv`, after which `check_conformance.py` passes; the
README of the translator says why (rml-core 75/76 at 82ab28d). The rml-fnml cases without
logical source still pass after the change of the dialect detection.

## 5. Not run, and why

- The cases that did not change (rml-fnml, rml-cc, rml-lv, rml-test-cases, and the unchanged
  cases of rml-core, rml-io, rml-star) were not run on `build/third_party-2026-12-16`:
  their files are those of the pinned commits. The CI run 49676836858 ran all of them with
  sg-java and translator 0.5.4: same statuses as pinned.
- pysparql-generate was not run on the pinned suites for the regression check (sg-java only,
  as `ci/check_conformance.py` reads), nor were the other RML engines (run by another agent,
  `../rml-engines`).
- The harness patch was not applied to kgc-bench; it was run from a copy of `harness/`
  (`scripts/latest-patched.sh`, `KGC_BENCH_ROOT` = kgc-bench).
- Nothing was pushed, merged, released or posted; the two drafts are in `drafts/`.

## 6. Files

- `conformance.csv`: translator 0.5.4; `branch-latest-suites-2026-12/conformance.csv`: the
  branch; `branch-with-harness-patch/conformance.csv`: the branch and the harness patch
  (0035a, 0006a); `pinned-regression/conformance.csv`: the branch on the pinned suites;
  `raw/`, `*/raw/`: generated queries and outputs.
- `kgc-bench-harness.patch`: the proposed change of `harness/database.py` and
  `harness/rdfcompare.py` (`git apply` in kgc-bench).
- `drafts/`: the two issue texts, the corrected `default.nq` of RMLSTC0003.
- `extra-cases/`: XB034d-CSV, XB034e-CSV, XB034f-XML and their statuses.
- `scripts/`: the commands as run (paths of the session's scratch directory for the copy of
  the harness and the extra cases), `casediff.py` (section 1), `engine-probes/`.
