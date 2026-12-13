"""Command-line interface: check before you submit, record after."""

from __future__ import annotations

import argparse
import sys

from .registry import DuplicateError, Registry


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="submission-registry",
        description="Append-only submission registry with duplicate detection.",
    )
    parser.add_argument(
        "--file", default="registry.jsonl",
        help="registry file path (default: registry.jsonl)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_check = sub.add_parser("check", help="check for duplicates before submitting")
    p_check.add_argument("name")
    p_check.add_argument("--organizer", default="")

    p_record = sub.add_parser("record", help="record a completed submission")
    p_record.add_argument("name")
    p_record.add_argument("--organizer", default="")
    p_record.add_argument("--status", default="submitted")
    p_record.add_argument("--by", default="", help="who recorded this entry")
    p_record.add_argument("--note", default="")
    p_record.add_argument("--allow-duplicate", action="store_true")

    p_search = sub.add_parser("search", help="search recorded submissions")
    p_search.add_argument("query")

    sub.add_parser("list", help="list all recorded submissions")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    registry = Registry(args.file)

    if args.command == "check":
        result = registry.check(args.name, args.organizer)
        if result["exact"] is not None:
            e = result["exact"]
            print(f"DUPLICATE: already recorded at {e.recorded_at} "
                  f"by {e.recorded_by or 'unknown'} (status={e.status})")
            return 1
        for entry, ratio in result["similar"]:
            print(f"POSSIBLE DUPLICATE ({ratio:.0%} similar): "
                  f"{entry.name!r} / {entry.organizer!r} at {entry.recorded_at}")
        if result["similar"]:
            return 2
        print("OK: no duplicates found")
        return 0

    if args.command == "record":
        try:
            entry = registry.record(
                args.name,
                organizer=args.organizer,
                status=args.status,
                recorded_by=args.by,
                note=args.note,
                allow_duplicate=args.allow_duplicate,
            )
        except DuplicateError as exc:
            print(f"REFUSED: {exc}", file=sys.stderr)
            return 1
        print(f"recorded: {entry.name!r} at {entry.recorded_at}")
        return 0

    if args.command == "search":
        for e in registry.search(args.query):
            print(f"{e.recorded_at}  {e.name}  /  {e.organizer}  [{e.status}]")
        return 0

    if args.command == "list":
        for e in registry.entries:
            print(f"{e.recorded_at}  {e.name}  /  {e.organizer}  [{e.status}]")
        print(f"total: {len(registry)}")
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
