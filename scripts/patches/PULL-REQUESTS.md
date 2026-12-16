# Pull requests of the patches

The patches in this directory fix defects of the RML engines found while running the conformance
suites and GTFS-Madrid-Bench. Each comes with tests in the engine's own test suite. 35 of the 37
patches were proposed upstream as pull requests from 2026-11-27. Of the other two, the join fix of
SDM-RDFizer was already in SDM-RDFizer, and the self-join fix of RMLMapper (patch 0005) is
reported in issue [#288](https://github.com/RMLio/rmlmapper-java/issues/288). State on 2026-12-16:
FlexRML 3.2.0 (2026-12-14) includes its two pull requests. The tag v0.1.4 of BURP (2026-12-15)
includes its two, but v0.1.4 is not published yet (no GitHub release, not on Maven Central). The
other changes are not in a release of their engine yet.

| Engine | Repository | Pull requests | State |
|---|---|---|---|
| BURP | kg-construct/BURP | [#31](https://github.com/kg-construct/BURP/pull/31), [#32](https://github.com/kg-construct/BURP/pull/32) | merged |
| FlexRML | wintechis/flex-rml | [#9](https://github.com/wintechis/flex-rml/pull/9), [#10](https://github.com/wintechis/flex-rml/pull/10) | merged |
| Morph-KGC | morph-kgc/morph-kgc | [#408](https://github.com/morph-kgc/morph-kgc/pull/408) to [#415](https://github.com/morph-kgc/morph-kgc/pull/415) | merged |
| SDM-RDFizer | SDM-TIB/SDM-RDFizer | [#129](https://github.com/SDM-TIB/SDM-RDFizer/pull/129) to [#133](https://github.com/SDM-TIB/SDM-RDFizer/pull/133) | merged (#133 applied by hand) |
| RMLMapper | RMLio/rmlmapper-java | [#284](https://github.com/RMLio/rmlmapper-java/pull/284) to [#287](https://github.com/RMLio/rmlmapper-java/pull/287) | open |
| RMLStreamer | RMLio/RMLStreamer | [#64](https://github.com/RMLio/RMLStreamer/pull/64) | open |
| RocketRML | semantifyit/RocketRML | [#49](https://github.com/semantifyit/RocketRML/pull/49) to [#54](https://github.com/semantifyit/RocketRML/pull/54) | open |
| RPT | Scaseco/R2-RML-Toolkit | [#14](https://github.com/Scaseco/R2-RML-Toolkit/pull/14) to [#17](https://github.com/Scaseco/R2-RML-Toolkit/pull/17) | open |
| CARML | carml/carml-jar | [#451](https://github.com/carml/carml-jar/pull/451) | merged (2026-12-14) |

Three later fixes are also merged: Morph-KGC [#416](https://github.com/morph-kgc/morph-kgc/pull/416)
(patch 0009), SDM-RDFizer [#134](https://github.com/SDM-TIB/SDM-RDFizer/pull/134) (patch 0007) and
[#136](https://github.com/SDM-TIB/SDM-RDFizer/pull/136).
