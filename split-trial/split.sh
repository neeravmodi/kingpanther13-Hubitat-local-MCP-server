#!/bin/bash
# Build the normal one-file server from this checkout, then split it into main + two helpers in split-trial/built/.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; repo="$(dirname "$here")"; work="$(mktemp -d)"; trap 'rm -rf "$work"' EXIT
(cd "$repo" && python3 tools/build-release-app.py)
cp "$repo/dist/hubitat-mcp-server.groovy" "$work/full.groovy"; cp "$here"/*.py "$work/"
cd "$work"; export SPLIT_REPO="$repo"
python3 split_guide.py
python3 split_code.py
python3 fix_log_reader.py
echo '--- check_names: every "missing" list must be empty'; python3 check_names.py
echo '--- check_bare_calls: look at each hit'; python3 check_bare_calls.py
mkdir -p "$here/built"
cp main.groovy "$here/built/mcp-rule-server.groovy"; cp helper.groovy "$here/built/mcp-rules-helper.groovy"; cp admin.groovy "$here/built/mcp-admin-helper.groovy"
