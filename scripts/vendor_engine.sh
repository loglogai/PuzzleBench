#!/usr/bin/env bash
# Refresh engine/vendor from a clone of https://github.com/increpare/PuzzleScript
# usage: scripts/vendor_engine.sh /path/to/PuzzleScript
set -euo pipefail
src="${1:?path to upstream PuzzleScript clone}"
here="$(cd "$(dirname "$0")/.." && pwd)"
dst="$here/engine/vendor"
mkdir -p "$dst/js/codemirror"
for f in storagewrapper bitvec level languageConstants globalVariables debug font rng riffwave sfxr colorhelpers colors engine parser compiler soundbar; do
  cp "$src/src/js/$f.js" "$dst/js/"
done
cp "$src/src/js/codemirror/stringstream.js" "$dst/js/codemirror/"
cp "$src/LICENSE" "$dst/LICENSE"
commit="$(git -C "$src" log -1 --format='%H (%cd)')"
cat > "$dst/VENDOR.md" <<EOF
# Vendored PuzzleScript engine

Upstream: https://github.com/increpare/PuzzleScript (MIT, see LICENSE)
Commit: $commit

Only the engine files loaded by upstream \`src/tests/run_tests_node.js\` are vendored (no editor, no rendering).
Refresh with \`scripts/vendor_engine.sh <path-to-upstream-clone>\`.
EOF
echo "vendored $commit"
echo "now run: node engine/fidelity_test.js && uv run pytest"
