"""Core registry logic.

A registry is an append-only JSON Lines file. Each line records one
submission (contest entry, event application, survey response, ...).
Before recording a new submission, callers check for duplicates so the
same item is never submitted twice — even when several people or agents
share one registry file.

Duplicate detection works on two levels:

1. Exact match on the normalized (name, organizer) pair.
2. Fuzzy match: normalized names that are very similar (difflib ratio
   at or above a threshold) for the same organizer are reported as
   possible duplicates, catching spacing/punctuation variants and
   small typos.
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path

_WHITESPACE = re.compile(r"\s+")
_PUNCT = re.compile(r"[^\w\s]", re.UNICODE)


def normalize(text: str) -> str:
    """Normalize a name for comparison.

    Lowercases, strips accents, removes punctuation, and collapses
    whitespace so that e.g. "Spring  Contest!" and "spring contest"
    compare equal. Works for non-Latin scripts too (Hangul, kana, ...).
    """
    text = unicodedata.normalize("NFKC", text or "")
    text = "".join(
        ch for ch in unicodedata.normalize("NFKD", text)
        if not unicodedata.combining(ch)
    )
    text = _PUNCT.sub(" ", text.lower())
    return _WHITESPACE.sub(" ", text).strip()


@dataclass
class Entry:
    """One recorded submission."""

    name: str
    organizer: str = ""
    status: str = "submitted"
    recorded_by: str = ""
    recorded_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")
    )
    note: str = ""

    @property
    def key(self) -> tuple[str, str]:
        return (normalize(self.name), normalize(self.organizer))

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)

    @classmethod
    def from_json(cls, line: str) -> "Entry":
        data = json.loads(line)
        known = {f for f in cls.__dataclass_fields__}  # type: ignore[attr-defined]
        return cls(**{k: v for k, v in data.items() if k in known})


class DuplicateError(Exception):
    """Raised when recording an entry that already exists."""

    def __init__(self, existing: Entry):
        self.existing = existing
        super().__init__(
            f"duplicate submission: {existing.name!r} "
            f"(organizer={existing.organizer!r}, recorded_at={existing.recorded_at})"
        )


class Registry:
    """An append-only submission registry backed by a JSONL file."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self._entries: list[Entry] = []
        if self.path.exists():
            for line in self.path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line:
                    self._entries.append(Entry.from_json(line))

    def __len__(self) -> int:
        return len(self._entries)

    @property
    def entries(self) -> list[Entry]:
        return list(self._entries)

    def find_exact(self, name: str, organizer: str = "") -> Entry | None:
        key = (normalize(name), normalize(organizer))
        for entry in self._entries:
            if entry.key == key:
                return entry
        return None

    def find_similar(
        self, name: str, organizer: str = "", threshold: float = 0.85
    ) -> list[tuple[Entry, float]]:
        """Return possible duplicates with similarity scores, best first.

        Only entries from the same organizer (after normalization) are
        considered; an empty organizer matches any organizer.
        """
        target_name = normalize(name)
        target_org = normalize(organizer)
        results: list[tuple[Entry, float]] = []
        for entry in self._entries:
            entry_name, entry_org = entry.key
            if target_org and entry_org and entry_org != target_org:
                continue
            ratio = SequenceMatcher(None, target_name, entry_name).ratio()
            if ratio >= threshold:
                results.append((entry, ratio))
        results.sort(key=lambda pair: pair[1], reverse=True)
        return results

    def check(self, name: str, organizer: str = "") -> dict:
        """Pre-submission duplicate check.

        Returns {"exact": Entry|None, "similar": [(Entry, ratio), ...]}.
        Call this before submitting anything; if "exact" is set, the
        item was already submitted and must not be sent again.
        """
        exact = self.find_exact(name, organizer)
        similar = [
            pair for pair in self.find_similar(name, organizer)
            if pair[0] is not exact
        ]
        return {"exact": exact, "similar": similar}

    def record(
        self,
        name: str,
        organizer: str = "",
        status: str = "submitted",
        recorded_by: str = "",
        note: str = "",
        allow_duplicate: bool = False,
    ) -> Entry:
        """Append a submission to the registry.

        Raises DuplicateError if an exact duplicate already exists,
        unless allow_duplicate=True. The file is only ever appended
        to; existing lines are never rewritten.
        """
        existing = self.find_exact(name, organizer)
        if existing is not None and not allow_duplicate:
            raise DuplicateError(existing)
        entry = Entry(
            name=name,
            organizer=organizer,
            status=status,
            recorded_by=recorded_by,
            note=note,
        )
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(entry.to_json() + "\n")
        self._entries.append(entry)
        return entry

    def search(self, query: str) -> list[Entry]:
        """Substring search over normalized name and organizer."""
        q = normalize(query)
        return [
            e for e in self._entries
            if q in normalize(e.name) or q in normalize(e.organizer)
        ]
