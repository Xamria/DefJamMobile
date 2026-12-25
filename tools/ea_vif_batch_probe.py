#!/usr/bin/env python3
"""Compare VIF UNPACK layouts across multiple EAGL objects in an EA archive.

The output preserves raw stream fingerprints and aggregates format/address
patterns. It intentionally does not infer skinning semantics.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

try:
    from .resource_import import read_archive_index
    from .ea_vif_probe import inspect_entry
except ImportError:  # direct execution: python tools/ea_vif_batch_probe.py
    from resource_import import read_archive_index
    from ea_vif_probe import inspect_entry


def summarize_inventory(results: list[dict]) -> dict:
    formats = Counter()
    addresses = Counter()
    payload_hashes = Counter()
    draw_count = 0
    model_count = 0
    unpack_count = 0
    for result in results:
        for model in result["models"]:
            model_count += 1
            for draw in model["draws"]:
                draw_count += 1
                for row in draw["unpacks"]:
                    unpack_count += 1
                    formats[f"0x{row['format']:X}"] += 1
                    addresses[f"0x{row['vu_address']:03X}"] += 1
                    payload_hashes[row["payload_sha256"]] += 1
    return {
        "schema": 1,
        "archive": results[0]["archive"] if results else None,
        "entry_count": len(results),
        "model_count": model_count,
        "draw_count": draw_count,
        "unpack_count": unpack_count,
        "format_counts": dict(sorted(formats.items())),
        "vu_address_counts": dict(sorted(addresses.items())),
        "unique_payload_hashes": len(payload_hashes),
        "repeated_payload_hashes": {
            key: count for key, count in sorted(payload_hashes.items()) if count > 1
        },
    }


def inspect_archive(archive: Path, entry_names: list[str], max_entries: int) -> dict:
    _, archive_entries = read_archive_index(archive)
    available = [entry.name for entry in archive_entries if entry.name.lower().endswith(".o")]
    if entry_names:
        requested = entry_names
    else:
        requested = available[:max_entries]
    if not requested:
        raise ValueError(f"No .o entries selected from {archive}")
    missing = [name for name in requested if name.lower() not in {n.lower() for n in available}]
    if missing:
        raise ValueError("Entries not found in archive: " + ", ".join(missing))
    results = [inspect_entry(archive, name, archive_entries) for name in requested]
    return {"summary": summarize_inventory(results), "entries": results}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--entry", action="append", default=[],
                        help="Specific .o entry; repeat to compare several")
    parser.add_argument("--all", action="store_true",
                        help="Inspect the first --max-entries .o entries in archive order")
    parser.add_argument("--max-entries", type=int, default=8)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        if not args.archive.is_file():
            raise FileNotFoundError(args.archive)
        if args.max_entries < 1:
            raise ValueError("--max-entries must be positive")
        if not args.entry and not args.all:
            parser.error("specify --entry at least once or use --all")
        result = inspect_archive(args.archive, args.entry, args.max_entries)
        if args.output.exists():
            raise FileExistsError(f"Refusing to overwrite {args.output}")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, KeyError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result["summary"], indent=2))
    print(f"VIF batch inventory: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
