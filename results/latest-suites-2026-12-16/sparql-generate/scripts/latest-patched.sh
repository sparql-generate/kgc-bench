#!/bin/sh
# conformance of the translator working copy on the changed cases of the latest suites (sg-java, pysparql-generate)
# usage: latest.sh <results dir> [cases...]
K=/mnt/nvme0/dev/github.com/sparql-generate/kgc-bench; export KGC_BENCH_ROOT=$K; cd /tmp/claude-1001/s/796520261205/scratchpad/sg-latest/kgcb-patched || exit 1
out=$1; shift
export KGC_BENCH_THIRD_PARTY=$K/build/third_party-2026-12-16
export RML2SG_DIR=/mnt/nvme0/dev/github.com/sparql-generate/rml-to-sparql-generate-latest-suites
export KGC_BENCH_RESULTS=$out
export KGC_BENCH_PYSG_PYTHON=$HOME/.venvs/pysg/bin/python
exec $HOME/.venvs/kgc-bench/bin/python -m harness.conformance --suites rml-core rml-io rml-star --modes translated \
  --engines sg-java pysparql-generate --jobs 2 --update --only "$@"
