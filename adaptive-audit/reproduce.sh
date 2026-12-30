#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
TEMP=$(mktemp -d)
trap 'rm -rf "$TEMP"' EXIT HUP INT TERM
python -B -m unittest discover -s adaptive-audit -p 'test*.py' -v
python -B search-audit/verify.py
python -B adaptive-audit/study.py --split held-out --out "$TEMP"
for file in episodes.csv maps.json summary.json SHA256SUMS; do
    cmp "$TEMP/$file" "adaptive-audit/evidence/$file"
done
python -B adaptive-audit/verify.py adaptive-audit/evidence
python -B adaptive-audit/stopping_sensitivity.py "$TEMP/stopping-sensitivity.json"
cmp "$TEMP/stopping-sensitivity.json" adaptive-audit/evidence/stopping-sensitivity.json
printf '\nArchived bytes reproduced exactly.\n'
