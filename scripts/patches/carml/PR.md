Title: Register FnO function implementations in the CLI
Base: carml/carml-jar `rml-cg`; head: maximelefrancois86/carml-jar `cli-function-descriptions`
(pushed, commit dbe07c5; the pull request itself is not opened yet)

On the `rml-cg` branch, the `map` command cannot run any function. Every
`rml:functionExecution` fails with

```
io.carml.functions.FunctionEvaluationException: no function registered for function IRI [http://users.ugent.be/~bjdmeest/function/grel.ttl#toUpperCase]
```

For example, this happens with the RML-FNML test case RMLFNMLTC0002-CSV, run as
`java -jar carml-jar-rdf4j-*.jar map -m mapping.ttl -o out.nq`. The library's own test suite
(`carml-test-cases`) registers the GREL and IDLab implementations and the suite's function
descriptions on the builder (`TestRmlFnmlTestCases.executeMapping`), but the CLI does not.

This PR:

- adds `grel-functions-java` and `idlab-functions-java` to `carml-runner`, and registers their
  FnO implementation descriptions from the classpath (`grel_java_mapping.ttl`,
  `fno/functions_idlab.ttl`, `fno/functions_idlab_classes_java_mapping.ttl`); the versions are
  those of `carml-test-cases` (v0.10.1 and 1.4.0);
- adds `-fd`/`--function-descriptions <file>[,<file>...]` to register further FnO descriptions,
  such as the `fno:Function` and `fno:Parameter` declarations of the functions a mapping calls
  (for example `rml-fnml/test-cases/functions.ttl`);
- adds the JitPack repository, where `grel-functions-java` is published;
- adds a test: a mapping that calls `grel:toUpperCase`, with its description.

With this change and `-fd rml-fnml/test-cases/functions.ttl`, the CLI runs the RML-FNML cases
that call GREL and IDLab functions. `mvn install` passes, tests included.

Happy to adjust the option name, or to drop the bundled libraries if you prefer them as a
plug-in (`RmlMapperConfigurer`).
