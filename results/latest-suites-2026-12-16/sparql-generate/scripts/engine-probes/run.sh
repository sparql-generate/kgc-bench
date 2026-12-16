#!/bin/sh
# run each probe query on both engines
cd "$(dirname "$0")"
J=/mnt/nvme0/dev/github.com/sparql-generate/kgc-bench/engines/sparql-generate-2.6.4.jar
PY="env PYTHONPATH=/mnt/nvme0/dev/github.com/sparql-generate/kgc-bench/engines/pysparql-generate/src $HOME/.venvs/pysg/bin/python -m sparql_generate.cli"
for q in "$@"; do
  fmt=NT; grep -q GRAPH $q && fmt=NQUADS
  echo "=== $q java ($fmt)"; /usr/lib/jvm/java-21-openjdk-amd64/bin/java -jar $J -d . -q $q -o out-java.txt -l WARN -fo $fmt 2>&1 | tail -5; echo "exit $?"; cat out-java.txt
  echo "=== $q py"; $PY -d . -q $q -o $PWD/out-py.txt -l WARN -fo $fmt 2>&1 | tail -5; cat out-py.txt
  rm -f out-java.txt out-py.txt
done
