#!/usr/bin/env python3
"""Batch-export real EAGL model meshes from one Def Jam BIGF/VIV archive."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from resource_import import read_archive_index
from ea_eagl_mesh import export_entry


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--max-entries", type=int, default=100)
    args = parser.parse_args()
    if args.max_entries < 1:
        parser.error("--max-entries must be positive")
    if not args.archive.is_file():
        print(f"ERROR: archive not found: {args.archive}", file=sys.stderr)
        return 1

    _, entries = read_archive_index(args.archive)
    candidates = [e for e in entries if Path(e.name).suffix.lower() == ".o"][:args.max_entries]
    args.output_dir.mkdir(parents=True, exist_ok=True)
    results, errors = [], []
    for entry in candidates:
        output = args.output_dir / f"{entry.index:05d}_{Path(entry.name).stem}.glb"
        try:
            summary = export_entry(args.archive, entry.name, output)
            summary["output"] = output.name
            results.append(summary)
            print(f"EXPORTED {entry.index:05d} {entry.name}: {summary['vertices']} vertices / {summary['triangles']} triangles")
        except Exception as exc:
            errors.append({"entry_index": entry.index, "entry": entry.name, "error": str(exc)})
    report = {
        "schema": 1,
        "archive": args.archive.name,
        "object_entries_seen": len(candidates),
        "models_exported": len(results),
        "failures": len(errors),
        "models": results,
        "errors": errors
    }
    (args.output_dir / "batch_export_manifest.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({k: report[k] for k in ("object_entries_seen", "models_exported", "failures")}, indent=2))
    return 0 if results else 1


if __name__ == "__main__":
    raise SystemExit(main())
