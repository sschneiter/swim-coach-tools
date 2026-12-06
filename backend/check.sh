#!/usr/bin/env bash
# Pre-merge check: run before merging any branch. Ends with PASS or FAIL.
#
#   1. All tests (pytest). Skipped tests count as a failure: they skip when the sample
#      programs or photos are missing, and a check that tested nothing must not pass.
#   2. The photo benchmark (bench/photo_bench.py): fails if any sample program scores
#      worse than bench/results/baseline.json.
#
# Run from anywhere:  backend/check.sh
# The sample programs and cached photo readings hold kids' names, so they live only on
# this Mac; that's why this runs here and not on GitHub.

set -u
cd "$(dirname "$0")"
PY=.venv/bin/python
[ -f secrets/vision-sa.json ] && export GOOGLE_APPLICATION_CREDENTIALS="$PWD/secrets/vision-sa.json"

fail=0
log=$(mktemp)

echo "== 1/2 Tests"
$PY -m pytest tests/ -q -rs -p no:warnings >"$log" 2>&1
tests_rc=$?
summary=$(tail -n 1 "$log")
echo "   $summary"
if [ $tests_rc -ne 0 ]; then
  grep -E "^(FAILED|ERROR)" "$log" | sed 's/^/   /'
  echo "   Tests failed."
  fail=1
elif grep -q "skipped" <<<"$summary"; then
  grep -E "^SKIPPED" "$log" | sed 's/^/   /'
  echo "   Some tests were skipped because sample files are missing."
  fail=1
fi

echo "== 2/2 Photo benchmark (about 6 minutes)"
$PY bench/photo_bench.py >"$log" 2>&1
bench_rc=$?
grep -E "^TOTAL" "$log" | sed 's/^/   /'
if [ $bench_rc -ne 0 ]; then
  grep -E "WORSE|Error|Traceback" "$log" | sed 's/^/   /'
  echo "   The benchmark found results worse than the baseline (or crashed)."
  fail=1
fi
rm -f "$log"

echo
if [ $fail -eq 0 ]; then
  echo "PASS: safe to merge."
else
  echo "FAIL: fix the problems above before merging."
fi
exit $fail
