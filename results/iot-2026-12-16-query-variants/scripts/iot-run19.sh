#!/bin/bash
# Measure 2026-12-16-iri-safe (Maxime, 2026-12-16): GTFS scale 10, translated query, the same
# with each IRI-safe expression reduced to ENCODE_FOR_URI(STR(x)), and hand-written query;
# pysparql-generate and the Java engine, five cold runs each. Same settings as run18.
set -u
export XDG_RUNTIME_DIR=/run/user/$(id -u) DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$(id -u)/bus
unset DISPLAY WAYLAND_DISPLAY
B=~/kgc-bench; cd $B
export KGC_BENCH_MEM_CAP=24G KGC_BENCH_MEM_TOTAL=26G KGC_BENCH_CPUS=2-11
export KGC_BENCH_PUBLIC_LOG=/var/www/html/mqtt/benchmark.log KGC_BENCH_WORK=$HOME/work
. ~/.venvs/kgc-bench/bin/activate
ID=2026-12-16-iri-safe
plog() { echo "$(date -Iseconds) campaign=$ID event=$*" >> $KGC_BENCH_PUBLIC_LOG; }
plog start
RUNS=5 python ~/measure-iri-safe.py $HOME/work/iri-safe 10 > $HOME/run19.log 2>&1
plog "end exit=$?"
cd $HOME/work/iri-safe && for e in pysparql-generate-translated sg-java-translated; do
  a=$(LC_ALL=C sort -u $e/out.nt | md5sum); b=$(LC_ALL=C sort -u $e-simplified/out.nt | md5sum)
  echo "$e same=$([ "$a" = "$b" ] && echo yes || echo no)" >> $HOME/run19.log; done
plog compared
