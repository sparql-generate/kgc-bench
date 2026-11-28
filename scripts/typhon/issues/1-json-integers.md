Title: Reproducing the KGCW 2026 RML-Core results: JSON integers written as plain literals (RMLTC0002a-JSON)

Hello, and thanks for Typhon-RML. I am trying to reproduce the RML-Core results of
`evaluation/kgcw-2026` (66 of 76 cases), and I get fewer passing cases (34 of 76), so I am
probably running it wrongly. Could you tell me what differs from your setup?

**What I run**, in the directory of each test case (the steps of
`evaluation/kgcw-2026/test-runner/run_tests.py`):

1. `java -jar typhon-rml.jar --rml-mapping mapping.ttl` (the jar of release v0.3), then
   `template.vm` copied into `data/`;
2. `jbang <CamelJBang.java> run --dep=mvn:com.cefriel:camel-chimera-mapping-template:4.6.0 route.xml ShutDownProcessor.java`
   on JBang 0.143.0 and Camel JBang 4.18.1 (I also tried 4.4.5 and 4.20.0), Java 21, Linux.

The test cases are those of kg-construct/rml-core at `03bbc20` (2026-03-25).

**Case RMLTC0002a-JSON.** The generated `template.vm` is the same as the one in
`evaluation/kgcw-2026/rml-core/test-cases/RMLTC0002a-JSON/`. The output is:

```
<http://example.com/10/Venus> <http://www.w3.org/1999/02/22-rdf-syntax-ns#type> <http://xmlns.com/foaf/0.1/Person> .
<http://example.com/10/Venus> <http://example.com/id> "10" .
<http://example.com/10/Venus> <http://xmlns.com/foaf/0.1/name> "Venus" .
```

and the expected output is:

```
<http://example.com/10/Venus> <http://xmlns.com/foaf/0.1/name> "Venus" .
<http://example.com/10/Venus> <http://example.com/id> "10"^^<http://www.w3.org/2001/XMLSchema#integer> .
<http://example.com/10/Venus> <http://www.w3.org/1999/02/22-rdf-syntax-ns#type> <http://xmlns.com/foaf/0.1/Person> .
```

The JSON value `"ID": 10` is a number, so its natural datatype is `xsd:integer`. The template
writes `"${i.bbbjabd}"` with no datatype. With the comparison of `run_tests.py`
(`to_isomorphic(graph_expected) == to_isomorphic(graph_produced)`, rdflib 7.0.0), the two
graphs are not isomorphic. The same difference makes several other JSON cases fail
(RMLTC0007c-JSON, RMLTC0008a-JSON, ...).

Is a newer Chimera or mapping-template needed, or another Camel JBang version? Which versions
did you use for the KGCW 2026 run?

One more detail, in case it matters: on Linux, the route never picks up the source from
`file:./?fileName=student.json&noop=true` (Camel polls `.` and finds nothing until the time
limit); with the absolute path of the directory in `route.xml` it runs. Is that expected?
