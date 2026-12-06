#!/bin/bash
# Prototype: measure the size of each reference program's exact enumeration.
# usage (inside task1-textbook/): bash survey/metrics_prototype/measure.sh pilot/problems/reference/*.wppl
# Prints, per program: total enumeration work (top-level paths + paths cut off by condition + leaves of nested Infer calls), and its parts.
HERE="$(cd "$(dirname "$0")" && pwd)"
W="$HERE/../../pilot/node_modules/.bin/webppl"
TMP="$(mktemp -d)"
for f in "$@"; do
  id=$(basename "$f" .wppl)
  cat "$HERE/pre.wppl" "$f" "$HERE/post.wppl" > "$TMP/$id.wppl"
  (cd "$HERE" && "$W" "$TMP/$id.wppl" --require ./wcount 2>&1 | grep -E "METRIC|Error" | head -1 | sed "s/^/$id /")
done
rm -rf "$TMP"
