#!/usr/bin/env python3
"""Extract supported EA type-2 textures from .ssh entries in a Def Jam VIV archive."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from resource_import import read_archive_index
from shps_extract import SHPS_MAGIC, ShpsFormatError, decode_refpack
from ea_texture_extract import extract_type2_textures


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--entry", action="append", default=[], help="Exact .ssh entry name to extract; repeatable")
    args = parser.parse_args()
    if not args.archive.is_file():
        print(f"ERROR: archive not found: {args.archive}", file=sys.stderr)
        return 1

    _, entries = read_archive_index(args.archive)
    sources = [e for e in entries if Path(e.name).suffix.lower() == ".ssh"]
    if args.entry:
        wanted = {name.lower() for name in args.entry}
        sources = [e for e in sources if e.name.lower() in wanted]
        missing = wanted - {e.name.lower() for e in sources}
        if missing:
            raise ValueError(f"Requested .ssh entries not found: {sorted(missing)}")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    decoded_dir = args.output_dir / "decoded"
    decoded_dir.mkdir(parents=True, exist_ok=True)
    results, errors = [], []
    for entry in sources:
        try:
            with args.archive.open("rb") as stream:
                stream.seek(entry.offset)
                raw = stream.read(entry.size)
            if len(raw) != entry.size:
                raise IOError("truncated .ssh archive entry")
            if raw.startswith(b"\x10\xfb"):
                decoded, consumed, trailing = decode_refpack(raw)
            else:
                decoded, consumed, trailing = raw, len(raw), 0
            if not decoded.startswith(SHPS_MAGIC):
                raise ShpsFormatError("decoded entry is not SHPS")
            stem = f"{entry.index:05d}_{Path(entry.name).stem}"
            decoded_path = decoded_dir / f"{stem}.shps"
            decoded_path.write_bytes(decoded)
            output = args.output_dir / "textures" / stem
            manifest = extract_type2_textures(decoded_path, output)
            results.append({
                "entry_index": entry.index,
                "entry": entry.name,
                "compressed_size": len(raw),
                "decoded_size": len(decoded),
                "refpack_bytes_consumed": consumed,
                "refpack_trailing_bytes": trailing,
                "textures_extracted": manifest["textures_extracted"],
                "texture_names": [t["directory_name"] for t in manifest["textures"]]
            })
        except Exception as exc:
            errors.append({"entry_index": entry.index, "entry": entry.name, "error": str(exc)})
    summary = {
        "schema": 1,
        "archive": args.archive.name,
        "ssh_entries_seen": len(sources),
        "entries_with_supported_textures": sum(1 for r in results if r["textures_extracted"]),
        "textures_extracted": sum(r["textures_extracted"] for r in results),
        "results": results,
        "errors": errors
    }
    (args.output_dir / "texture_archive_manifest.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({k: summary[k] for k in ("ssh_entries_seen", "entries_with_supported_textures", "textures_extracted", "errors")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
