**Draft, not posted.** Target: a comment on kg-construct/rml-io#182 (still open), or a new issue
"RMLSTC0003: default.nq is not valid N-Quads since ba6bf34".

---

Thanks for ba6bf34, which removes the `xsd:integer` datatype from the ages of RMLSTC0003.
The edit removed the statement terminator too: the five `foaf:age` lines of
`test-cases/RMLSTC0003/default.nq` (and of the output block of its README) now end with the
closing quote, without ` .`:

```
<http://example.org/0> <http://xmlns.com/foaf/0.1/age> "33"
<http://example.org/0> <http://xmlns.com/foaf/0.1/name> "Monica Geller" .
```

so the file is no longer valid N-Quads, and a test harness cannot parse the expected output
(rdflib: `Invalid line (Failed to eat [ \t]*\.[ \t]*(#.*)? ...)`).
The fix is to restore ` .` at the end of the five lines:

```diff
-<http://example.org/0> <http://xmlns.com/foaf/0.1/age> "33"
+<http://example.org/0> <http://xmlns.com/foaf/0.1/age> "33" .
```

(the same for the ages 34 to 37, in `default.nq` and in the README). With that change, the
output of the SPARQL-Generate implementation of RML (rml-to-sparql-generate, run by
SPARQL-Generate 2.6.4 and by pysparql-generate 0.4.5) is isomorphic to the expected output.
