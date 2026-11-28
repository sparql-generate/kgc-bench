#!/bin/sh
# Typhon-RML on a mapping, as its KGCW 2026 test runner runs it
# (evaluation/kgcw-2026/test-runner/run_tests.py at v0.3): in the directory of the
# mapping and its sources,
#   1. java -jar typhon-rml.jar --rml-mapping mapping.ttl  -> route.xml, template.vm
#   2. template.vm copied to data/ (the route reads ./data/template.vm)
#   3. the Camel route (its sources read from the absolute directory, see below) run by Camel JBang with Chimera's mapping-template component
#      and the runner's ShutDownProcessor (stops the JVM after one output)
# Camel JBang is pinned (scripts/typhon/CamelJBang.java), its downloads go to
# engines/jbang-home (never ~/.jbang nor ~/.m2), and nothing may open a window
# (headless JVM, no DISPLAY: JBang asks for trust in a Swing dialog).
#
#   scripts/typhon/typhon.sh <engines dir> <java> <mapping file name> [heap]
#
# heap: the -Xmx of both JVMs (the performance runs), none by default.
set -e
engines=$1; java=$2; mapping=$3; heap=${4:-}
here=$(cd "$(dirname "$0")" && pwd)
. "$here/../../versions.env"
unset DISPLAY WAYLAND_DISPLAY
export JAVA_HOME=$(dirname "$(dirname "$java")")
export JBANG_DIR="$engines/jbang-home" JBANG_CACHE_DIR="$engines/jbang-home/cache"
export JBANG_REPO="$engines/jbang-home/m2"
export JAVA_TOOL_OPTIONS="-Djava.awt.headless=true -Dmaven.repo.local=$JBANG_REPO${heap:+ -Xmx$heap}"
"$java" -jar "$engines/typhon-rml-$TYPHON_RML_VERSION.jar" --rml-mapping "$mapping"
[ -s route.xml ] && [ -s template.vm ] || { echo "ERROR: route.xml or template.vm not generated" >&2; exit 1; }
mkdir -p data && cp template.vm data/
# the file consumers of the route read "file:./": on Linux, Camel JBang (4.4.5, 4.18.1
# and 4.20.0 tried) starts the route but never picks the file up from "./" (it polls "."
# and finds nothing), and the run hangs until its time limit; the same route with the
# absolute path of the directory runs. Rewritten so, the only change to what Typhon-RML
# writes (route.xml is meant to be edited, README "Customization").
sed -i "s#<from uri=\"file:\./?#<from uri=\"file:$PWD/?#g" route.xml
exec "$engines/jbang-$JBANG_VERSION/bin/jbang" "$here/CamelJBang.java" run \
    --dep=mvn:com.cefriel:camel-chimera-mapping-template:$CHIMERA_VERSION \
    route.xml "$here/ShutDownProcessor.java" < /dev/null
