Title: Join condition not tested in the generated template (RMLTC0030a-JSON)

Hello. With Typhon-RML v0.3 (same setup as in the previous issue: the steps of
`evaluation/kgcw-2026/test-runner/run_tests.py`, Chimera mapping-template 4.6.0), the
mapping of RML-Core test case RMLTC0030a-JSON (kg-construct/rml-core at `03bbc20`) produces
one `ex:practises` triple per student and per sport, instead of one per matching pair:

```
<http://example.com/resource/student_10> <http://example.com/ontology/practises> <http://example.com/resource/sport_100> .
<http://example.com/resource/student_10> <http://example.com/ontology/practises> <http://example.com/resource/sport_200> .
<http://example.com/resource/student_20> <http://example.com/ontology/practises> <http://example.com/resource/sport_100> .
<http://example.com/resource/student_20> <http://example.com/ontology/practises> <http://example.com/resource/sport_200> .
```

The expected output has only:

```
<http://example.com/resource/student_10> <http://example.com/ontology/practises> <http://example.com/resource/sport_100> .
```

In the generated `template.vm` (identical to the one in
`evaluation/kgcw-2026/rml-core/test-cases/RMLTC0030a-JSON/`), the inner loop over
`$dataframe_join_...` checks only that the references are not empty
(`$functions.checkStrings($refs)`) and never compares the child and parent values. The mapping
uses `rml:joinCondition` with `rml:childMap` / `rml:parentMap`. Is this form of join condition
supported, or should the mapping be written differently?
