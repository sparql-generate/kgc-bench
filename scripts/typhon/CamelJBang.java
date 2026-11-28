///usr/bin/env jbang "$0" "$@" ; exit $?
// Camel JBang, pinned: the launcher script of Apache Camel (Apache-2.0,
// dsl/camel-jbang/camel-jbang-main/dist/CamelJBang.java at tag camel-4.4.5) with
// the versions fixed, instead of "jbang camel@apache/camel", which resolves the
// catalog of the HEAD of apache/camel (an unpinned, remote script). Camel 4.18.1
// (LTS, 2026-03-23; kamelets 4.18.1, 2026-03-30): the last LTS release before
// Typhon-RML v0.3 (2026-04-14), the version of the KGCW 2026 evaluation. Camel
// 4.4.5, the Camel Chimera 4.6.0 is built on, starts the route but its file
// consumer never picks up the source (polls "." and finds nothing).
//JAVA 17+
//REPOS central=https://repo1.maven.org/maven2
//DEPS org.apache.camel:camel-bom:${camel.jbang.version:4.18.1}@pom
//DEPS org.apache.camel:camel-jbang-core:${camel.jbang.version:4.18.1}
//DEPS org.apache.camel.kamelets:camel-kamelets:${camel-kamelets.version:4.18.1}

package main;

import org.apache.camel.dsl.jbang.core.commands.CamelJBangMain;

public class CamelJBang {

    public static void main(String... args) {
        CamelJBangMain.run(args);
    }

}
