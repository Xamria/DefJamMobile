#!/usr/bin/env python3
"""Extract one read-only Def Jam EAGL object and export its decoded mesh to glTF."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from resource_import import read_archive_index
from shps_extract import decode_refpack, ShpsFormatError


def extract_decoded_elf(archive: Path, entry_name: str, output: Path) -> dict:
    _, entries = read_archive_index(archive)
    matches = [entry for entry in entries if entry.name.lower() == entry_name.lower()]
    if len(matches) != 1:
        raise ValueError(
            f"Expected exactly one archive entry named {entry_name!r}; found {len(matches)}"
        )
    entry = matches[0]
    with archive.open("rb") as stream:
        stream.seek(entry.offset)
        raw = stream.read(entry.size)
    if len(raw) != entry.size:
        raise IOError(f"Truncated archive entry: {entry.name}")
    if raw.startswith(b"\x10\xfb"):
        decoded, consumed, trailing = decode_refpack(raw)
    else:
        decoded, consumed, trailing = raw, len(raw), 0
    if decoded[:4] != b"\x7fELF":
        raise ValueError(f"{entry.name} did not decode to an ELF object")
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite {output}")
    output.write_bytes(decoded)
    return {
        "archive": archive.name,
        "entry": entry.name,
        "entry_index": entry.index,
        "compressed_size": len(raw),
        "decoded_size": len(decoded),
        "refpack_bytes_consumed": consumed,
        "refpack_trailing_bytes": trailing,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--entry", required=True)
    parser.add_argument("--output", type=Path, required=True, help="Output .gltf path")
    parser.add_argument("--work-dir", type=Path, default=Path("build/eagl-export"))
    args = parser.parse_args()

    try:
        if not args.archive.is_file():
            raise FileNotFoundError(args.archive)
        args.work_dir.mkdir(parents=True, exist_ok=True)
        elf_path = args.work_dir / "source.elf"
        extraction = extract_decoded_elf(args.archive, args.entry, elf_path)
        project = Path(__file__).resolve().parent / "eagl_exporter" / "DefJamEaglExporter.csproj"
        subprocess.run(
            ["dotnet", "run", "--project", str(project), "--configuration", "Release",
             "--", str(elf_path), str(args.output.resolve())],
            check=True,
        )
        print("SOURCE_EXTRACTION=" + str(extraction))
        return 0
    except (OSError, ValueError, ShpsFormatError, subprocess.CalledProcessError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
