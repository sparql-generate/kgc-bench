#!/bin/sh
# The engines of the KGCW Challenge 2026 report that have no binary release, built from
# the commits pinned in versions.env, and Typhon-RML and JBang (released artefacts,
# checked against their SHA-256). Into engines/; sources under build/src, Maven
# repository build/m2. Every build runs in a memory-capped scope when capped.sh is given
# (KGC_BENCH_CAPPED, e.g. ../pilotage/bin/capped.sh ceur 12G).
set -e
cd "$(dirname "$0")/.."
. ./versions.env
J21=${JAVA_HOME_BUILD:-/usr/lib/jvm/java-21-openjdk-amd64}
M2="$PWD/build/m2"
CAP=${KGC_BENCH_CAPPED:-}
mkdir -p engines build/src
src() { # dir repo commit
    [ -d "build/src/$1/.git" ] || git clone --quiet "$2" "build/src/$1"
    git -C "build/src/$1" fetch --quiet origin
    git -C "build/src/$1" checkout --quiet "$3"
}
mvn_() { # dir args...
    d=$1; shift
    (cd "build/src/$d" && JAVA_HOME=$J21 $CAP mvn -q -B -Dmaven.repo.local="$M2" "$@")
}
# CARML: its command line (RDF4J application) at the release tag, on JDK 25, the library
# (CARML_LIBRARY_VERSION) from Maven Central
J25=${JAVA_HOME_CARML:-/usr/lib/jvm/java-25-openjdk-amd64}
if [ ! -s "engines/carml-$CARML_VERSION.jar" ]; then
    src carml-jar "$CARML_JAR_REPO" "$CARML_JAR_COMMIT"
    (cd build/src/carml-jar && JAVA_HOME=$J25 $CAP mvn -q -B -Dmaven.repo.local="$M2" -Pquick -DskipTests \
        -Dspotless.check.skip=true install)
    cp build/src/carml-jar/carml-app/carml-app-rdf4j/target/carml-jar-rdf4j-$CARML_VERSION-$CARML_LIBRARY_VERSION.jar \
        "engines/carml-$CARML_VERSION.jar"
fi
echo "engines/carml-$CARML_VERSION.jar $(sha256sum "engines/carml-$CARML_VERSION.jar" | cut -c1-16)"
# MappingWeaver-java
if [ ! -s "engines/mappingweaver-$MAPPINGWEAVER_VERSION.jar" ]; then
    src MappingWeaver-java "$MAPPINGWEAVER_REPO" "$MAPPINGWEAVER_COMMIT"
    mvn_ MappingWeaver-java -DskipTests package
    cp "build/src/MappingWeaver-java/target/MappingWeaver-$MAPPINGWEAVER_VERSION.jar" \
        "engines/mappingweaver-$MAPPINGWEAVER_VERSION.jar"
fi
echo "engines/mappingweaver-$MAPPINGWEAVER_VERSION.jar"
# RMLViewer: its source tree at the tag, and its venv
R="engines/rmlviewer-$RMLVIEWER_VERSION"
if [ ! -f "$R/src/rmlviewer.py" ]; then
    src rmlviewer "$RMLVIEWER_REPO" "$RMLVIEWER_COMMIT"
    rm -rf "$R" && mkdir -p "$R"
    git -C build/src/rmlviewer archive "$RMLVIEWER_COMMIT" | tar -x -C "$R"
fi
PY=$(eval echo "$RMLVIEWER_PYTHON")
if [ ! -x "$PY" ]; then
    python3 -m venv "$(dirname "$(dirname "$PY")")"
    "$PY" -m pip install --quiet -r "$R/requirements.txt"
fi
echo "$R ($PY)"
# Typhon-RML and JBang
get() { # file url sha256
    if [ ! -s "engines/$1" ]; then
        curl -sSfL -o "engines/$1.part" "$2" && mv "engines/$1.part" "engines/$1"
    fi
    echo "$3  engines/$1" | sha256sum -c --quiet
}
get "typhon-rml-$TYPHON_RML_VERSION.jar" "$TYPHON_RML_URL" "$TYPHON_RML_SHA256"
if [ ! -x "engines/jbang-$JBANG_VERSION/bin/jbang" ]; then
    get "jbang-$JBANG_VERSION.zip" "$JBANG_URL" "$JBANG_SHA256"
    (cd engines && unzip -q "jbang-$JBANG_VERSION.zip" && rm "jbang-$JBANG_VERSION.zip")
fi
echo "engines/typhon-rml-$TYPHON_RML_VERSION.jar engines/jbang-$JBANG_VERSION"
