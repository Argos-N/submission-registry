#!/usr/bin/env bash
# End-to-end demo: check, record, then watch a duplicate get refused.
set -u
cd "$(dirname "$0")/.."
REG="$(mktemp -d)/registry.jsonl"

python3 -m submission_registry --file "$REG" check "National Poetry Contest 2026" --organizer "Arts Council"
python3 -m submission_registry --file "$REG" record "National Poetry Contest 2026" --organizer "Arts Council" --by demo
python3 -m submission_registry --file "$REG" check "national poetry contest 2026" --organizer "arts council"
echo "exit code: $? (1 = duplicate, do not submit again)"
python3 -m submission_registry --file "$REG" list
