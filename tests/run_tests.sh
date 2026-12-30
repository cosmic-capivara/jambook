#!/usr/bin/env bash
# Runs every Jambook browser test against a local copy of the app.
# Needs: python3, playwright (pip install playwright && python3 -m playwright install chromium).
# Optional: CHROME=/path/to/chrome to use an installed Chrome instead of Playwright's Chromium.
set -u
cd "$(dirname "$0")/.."
PORT=${PORT:-8765}
export JB_BASE="http://localhost:$PORT/"
python3 -m http.server "$PORT" >/dev/null 2>&1 &
SRV=$!
trap 'kill $SRV 2>/dev/null' EXIT
sleep 1
fail=0
for t in tests/test_add.py tests/test_new.py tests/test_sl.py tests/test_junk.py tests/test_crop.py tests/test_flow.py tests/test_direct.py tests/test_tools.py tests/test_sug.py tests/test_v82.py tests/test_v83.py tests/test_v86.py tests/test_v87.py tests/test_v88.py tests/test_v89.py tests/test_v90.py tests/test_v91.py; do
  out=$(python3 "$t" 2>&1)
  if echo "$out" | grep -qE '^FAIL|Traceback|leaked junk: \[.+\]|lost lyrics: \[.+\]|errors?: \[.+\]'; then
    echo "✗ $t"; echo "$out" | grep -E '^FAIL|Traceback|Error|leaked|lost|errors' | head -20; fail=1
  else
    echo "✓ $t ($(echo "$out" | grep -c '^OK') checks)"
  fi
done
exit $fail
