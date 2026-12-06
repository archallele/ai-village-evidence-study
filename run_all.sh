#!/bin/sh
# Reproduce the study from the public sources. Cache-first: a warm cache makes
# no requests; an empty private/ makes a fresh acquisition, at least 1 s apart.
# Model judgments are not rerun here (the model judge runs as a Claude Code
# subagent). Their saved scores are tracked in eval/; if the raw judge outputs
# are present in private/runs/, they are rescored and must reproduce the
# tracked scores.
#
# Every step must succeed: a failed test stops the run with a non-zero exit.
set -eu
cd "$(dirname "$0")"

run_test() {
  # Print the test's last line, but keep its exit status.
  out=$(python3 "$1") || { printf '%s\n' "$out"; echo "FAILED: $1" >&2; exit 1; }
  printf '%s\n' "$out" | tail -1
}

for d in 2026-11-11 2026-11-12 2026-11-13 2026-11-16 2026-11-17 2026-11-18 2026-11-19 2026-11-20; do
  python3 code/acquire.py events "$d" > /dev/null
done
# Historical fixture: GitLab's notes API refused anonymous reads on 23 November,
# which is why the study reads notes from the discussion feed. Fetch it
# explicitly so a fresh run records the same response (or fails visibly if
# GitLab has changed).
python3 code/acquire.py gitlab "projects/88808993/merge_requests/639/notes?per_page=100&page=1&sort=asc" > /dev/null
python3 code/derive.py
python3 code/i639_provenance.py > /dev/null
python3 code/population_exact.py > /dev/null
python3 code/r4_packets.py
python3 code/adjudicated.py > /dev/null
run_test tests/test_layer0.py
run_test tests/test_layer1.py
run_test tests/test_layer4.py
if [ -f private/runs/eval-1/output.jsonl ]; then
  python3 code/r4_analysis.py --check
  echo "judge outputs rescored: tracked eval/judge-results.json reproduced"
else
  echo "judge outputs not present: tracked scores in eval/ checked by tests/test_layer4.py only"
fi
