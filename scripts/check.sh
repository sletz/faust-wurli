#!/bin/bash
# The eight suites of faustcheck on the programs of faustcheck.json, some at a time: `scripts/check.sh [JOBS]`.
cd "$(dirname "$0")/.." && mkdir -p build
echo extremes jumps reinit sr precision pitch clicks long | tr ' ' '\n' |
  xargs -P "${1:-3}" -I{} sh -c 'python3 -m faustcheck {} faustcheck.json > build/check-{}.txt 2>&1; code=$?; grep -E "^\[(fail|\{\})|not judged|failed|Error" build/check-{}.txt | cut -c1-250; [ $code = 0 ]'
