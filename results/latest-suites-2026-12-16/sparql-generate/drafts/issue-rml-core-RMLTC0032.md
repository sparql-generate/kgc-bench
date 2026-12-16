**Draft, not posted.** Target: a new issue in kg-construct/rml-core.

Title: RMLTC0032a and RMLTC0032d: a language tag on a constant-valued object map, which the term generation rules do not give

---

RMLTC0032a and RMLTC0032d (added by #274) have an object map with a constant string and a
language map:

```turtle
rml:objectMap [
  rml:constant "Gaston Lagaffe";
  rml:languageMap [ rml:constant "fr-BE" ];
];
```

and their expected output has the language tag:

```
<http://example.com/Gaston> <http://www.w3.org/2000/01/rdf-schema#label> "Gaston Lagaffe"@fr-BE .
```

The text of the specification (at de2b55d) gives a plain literal instead:

- *Generated RDF term* (output.md): "If the term map is a constant-valued term map, then the
  generated RDF term is the term map's constant value." The term generation rules, where the
  language map is evaluated (rule 5), apply to reference-valued and template-valued term maps
  only.
- termmap.md, note in "Explicitly Defined Term Types": "Constant-valued term maps are not
  considered as having a term type". A language-taggable term map is "a term map with a term
  type of `rml:Literal`", so a constant-valued term map is not language-taggable, and a
  language map has no place on it.
- On the other hand, "Default Term Types" gives `rml:Literal` to an object map that "has a
  `rml:languageMap` property", whatever its kind of expression.

Both readings are defensible; the test cases and the text should agree. Two ways out:

1. keep the test cases, and say in the specification that a constant-valued object map whose
   constant is a string (a simple literal) and that has a language map generates a literal with
   that language tag (and, if wanted, the same for a datatype map); or
2. keep the text, and change RMLTC0032a and RMLTC0032d to the shortcut that RMLTC0028c uses,
   `rml:object "Gaston Lagaffe"@fr-BE`, or to a constant without language map.

The purpose of RMLTC0032a and RMLTC0032d is a triples map without logical source: option 2
keeps them on that purpose, without a second question about constants and language maps,
which a case of its own could then cover.

For information, the SPARQL-Generate implementation (rml-to-sparql-generate) now follows option 1,
for strings only, so that these cases pass.
