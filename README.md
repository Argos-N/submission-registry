# submission-registry

An append-only submission registry with duplicate detection, for people
and agents who submit to many contests, events, grants, and application
programs — and must never submit the same thing twice.

When several people (or several AI agents) share one application
pipeline, duplicate submissions happen quietly: the same contest gets
entered twice under slightly different names, or a summary says
"not submitted yet" when it actually was. This tool keeps a single
append-only record and checks every new submission against it first.

## How it works

- The registry is a plain **JSON Lines** file. Entries are only ever
  appended — never edited or deleted — so the history stays auditable
  and merges cleanly in git.
- `check` before submitting: exact matches on the normalized
  *(name, organizer)* pair are reported as duplicates, and
  near-identical names (spacing/punctuation variants, small typos)
  are flagged as possible duplicates.
- `record` after submitting: recording an exact duplicate is refused
  unless explicitly overridden.
- Normalization handles case, punctuation, accents, and non-Latin
  scripts (Hangul, kana, …), so `"Spring  Contest!"` and
  `"spring contest"` compare equal.

## Install

```bash
pip install .
# or run without installing:
python -m submission_registry --help
```

Requires Python 3.10+. No runtime dependencies.

## Usage

```bash
# 1. Before submitting anything, check for duplicates
submission-registry check "National Poetry Contest 2026" --organizer "Arts Council"
# OK: no duplicates found            (exit 0)
# POSSIBLE DUPLICATE (96% similar)…  (exit 2)
# DUPLICATE: already recorded at …   (exit 1)

# 2. After a successful submission, record it
submission-registry record "National Poetry Contest 2026" \
    --organizer "Arts Council" --by alice --note "receipt #1234"

# Recording the same item again is refused:
submission-registry record "national poetry contest 2026" --organizer "arts council"
# REFUSED: duplicate submission: …   (exit 1)

# Search and list
submission-registry search poetry
submission-registry list
```

Use `--file path/to/registry.jsonl` to keep separate registries
(e.g. one per team or per year).

Exit codes make `check` easy to wire into scripts and agent
workflows: `0` = safe to submit, `2` = review possible duplicates,
`1` = already submitted, do not send again.

## Python API

```python
from submission_registry import Registry, DuplicateError

registry = Registry("registry.jsonl")

result = registry.check("National Poetry Contest 2026", "Arts Council")
if result["exact"]:
    print("already submitted, skipping")
else:
    # ... perform the submission ...
    registry.record("National Poetry Contest 2026",
                    organizer="Arts Council", recorded_by="alice")
```

## Design notes

- **Append-only by design.** A registry that can be rewritten can
  lose history; this one cannot. Corrections are new entries with a
  note, not edits.
- **Recorder attribution.** Every entry stores who recorded it and
  when (UTC), so shared registries stay accountable.
- **No personal data required.** Entries hold only the submission
  name, organizer, status, recorder label, and an optional note.
  Keep phone numbers, addresses, and credentials out of notes.

## Tests

```bash
pip install pytest
pytest
```

## License

MIT — see [LICENSE](LICENSE).
