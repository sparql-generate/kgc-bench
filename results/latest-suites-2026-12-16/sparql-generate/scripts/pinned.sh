#!/bin/sh
# the translator working copy on the pinned suites (sg-java, translated), compared with ci/conformance-baseline.csv
cd /mnt/nvme0/dev/github.com/sparql-generate/kgc-bench || exit 1
out=$1
export RML2SG_DIR=/mnt/nvme0/dev/github.com/sparql-generate/rml-to-sparql-generate-latest-suites
export KGC_BENCH_RESULTS=$out
$HOME/.venvs/kgc-bench/bin/python -m harness.conformance --modes translated --engines sg-java --jobs 3 --quiet
$HOME/.venvs/kgc-bench/bin/python $RML2SG_DIR/ci/check_conformance.py $RML2SG_DIR/ci/conformance-baseline.csv $out/conformance.csv --suites pinned
