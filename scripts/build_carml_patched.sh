#!/bin/sh
# CARML with the patches of scripts/patches/carml/ (proposed upstream, scripts/patches/carml/PR.md):
# the command line of carml-jar at CARML_JAR_COMMIT, the patches applied with git am, built
# against the library at CARML_COMMIT (scripts/build_ceur_engines.sh builds it first), into
# engines/carml-<CARML_VERSION>+fno.jar. Prints the environment that points the harness at it:
#
#   eval "$(KGC_BENCH_CAPPED='../pilotage/bin/capped.sh ceur 12G' scripts/build_carml_patched.sh)"
#
# Never the scores of a release: the version column says "[patches: ...]".
set -e
cd "$(dirname "$0")/.."
. ./versions.env
J21=${JAVA_HOME_BUILD:-/usr/lib/jvm/java-21-openjdk-amd64}
M2="$PWD/build/m2"
CAP=${KGC_BENCH_CAPPED:-}
src=build/src/carml-jar-patched
jar="engines/carml-$CARML_VERSION+fno.jar"
if [ ! -s "$jar" ]; then
    rm -rf "$src"
    git clone --quiet "$CARML_JAR_REPO" "$src"
    git -C "$src" checkout --quiet "$CARML_JAR_COMMIT"
    git -C "$src" -c user.name=kgc-bench -c user.email=kgc-bench@invalid am -q \
        "$PWD"/scripts/patches/carml/*.patch
    (cd "$src" && JAVA_HOME=$J21 $CAP mvn -q -B -Dmaven.repo.local="$M2" -Pquick install) >&2
    cp "$src"/carml-app/carml-app-rdf4j/target/carml-jar-rdf4j-*-1.0.0-SNAPSHOT.jar "$jar"
fi
names=$(for p in scripts/patches/carml/*.patch; do sed -n 's/^Subject: \[PATCH[^]]*\] //p' "$p" | head -1; done | paste -sd, -)
echo "export KGC_BENCH_PIN_CARML_VERSION=$CARML_VERSION+fno"
echo "export KGC_BENCH_PATCHES='$names'"
# the declarations of the functions the RML-FNML cases call (fno:Function, fno:Parameter)
echo "export KGC_BENCH_CARML_FUNCTION_DESCRIPTIONS=$PWD/third_party/rml-fnml/test-cases/functions.ttl"
