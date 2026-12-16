#!/bin/sh
# conformance of the translator working copy on the changed cases of the latest suites (sg-java, pysparql-generate)
# usage: latest.sh <results dir> [cases...]
cd /mnt/nvme0/dev/github.com/sparql-generate/kgc-bench || exit 1
out=$1; shift
export KGC_BENCH_THIRD_PARTY=/tmp/claude-1001/s/796520261205/scratchpad/sg-latest/tp
export RML2SG_DIR=/mnt/nvme0/dev/github.com/sparql-generate/rml-to-sparql-generate-latest-suites
export KGC_BENCH_RESULTS=$out
export KGC_BENCH_PYSG_PYTHON=$HOME/.venvs/pysg/bin/python
exec $HOME/.venvs/kgc-bench/bin/python -m harness.conformance --suites rml-core --modes translated \
  --engines sg-java pysparql-generate --jobs 2 --update --only "$@"
