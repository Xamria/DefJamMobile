#!/usr/bin/env python3
"""Safely stage selected Def Jam BIGF/BIG4 resources for the Godot importer.

The source archives are read-only. Output files are written to a separate
folder and verified with SHA-256. No third-party packages are required.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import struct
import sys
from dataclasses import asdict, dataclass
from pathlib import Path, PurePosixPath
from typing import BinaryIO

PROFILES = {
    "fighters": [
        "ASSETS/V2CM.VIV",
        "ASSETS/V2CP_0.VIV",
        "ASSETS/V2CP_1.VIV",
        "ASSETS/V2CP_2.VIV",
        "ASSETS/V2CP_3.VIV",
        "ASSETS/V2IP.VIV",
        "ASSETS/V2TA.VIV",
        "ASSETS/V2WP.VIV",
        "MOTION/BASE00.VIV",
        "MOTION/BLAZIN.VIV",
        "MOTION/WRES_ALL.VIV",
    ],
}
RESOURCE_EXTENSIONS = {
    ".o", ".ssh", ".mnl", ".ord", ".orl", ".xml", ".dat", ".hdr",
    ".ai", ".loc", ".mpc", ".csi", ".evt", ".bin",
}
MAX_ENTRIES = 100_000
CHUNK_SIZE = 1024 * 1024


@dataclass(frozen=True)
class ArchiveEntry:
    index: int
    name: str
    offset: int
    size: int


class ArchiveFormatError(ValueError):
    pass


def _read_u32(stream: BinaryIO, offset: int, endian: str) -> int:
    stream.seek(offset)
    raw = stream.read(4)
    if len(raw) != 4:
        raise ArchiveFormatError(f"Truncated 32-bit field at 0x{offset:x}")
    return struct.unpack(endian + "I", raw)[0]


def _read_c_string(stream: BinaryIO, offset: int, limit: int) -> tuple[str, int]:
    stream.seek(offset)
    raw = bytearray()
    while stream.tell() < limit:
        byte = stream.read(1)
        if not byte:
            break
        if byte == b"\0":
            try:
                return raw.decode("ascii"), stream.tell()
            except UnicodeDecodeError as exc:
                raise ArchiveFormatError(
                    f"Non-ASCII entry name at 0x{offset:x}"
                ) from exc
        raw.extend(byte)
        if len(raw) > 4096:
            raise ArchiveFormatError(f"Entry name is too long at 0x{offset:x}")
    raise ArchiveFormatError(f"Unterminated entry name at 0x{offset:x}")


def _safe_relative_name(name: str) -> PurePosixPath:
    normalized = name.replace("\\", "/")
    parts = normalized.split("/")
    path = PurePosixPath(normalized)
    if (
        not normalized
        or normalized.startswith("/")
        or ":" in normalized
        or path.is_absolute()
        or any(part in ("", ".", "..") for part in parts)
    ):
        raise ArchiveFormatError(f"Unsafe archive entry path: {name!r}")
    return path


def read_archive_index(path: Path) -> tuple[str, list[ArchiveEntry]]:
    actual_size = path.stat().st_size
    if actual_size < 24:
        raise ArchiveFormatError("Archive is smaller than the 24-byte header")

    with path.open("rb") as stream:
        magic = stream.read(4)
        if magic not in (b"BIGF", b"BIG4"):
            raise ArchiveFormatError(f"Unsupported signature: {magic!r}")

        declared_size = _read_u32(stream, 4, "<")
        count = _read_u32(stream, 8, ">")
        if declared_size != actual_size:
            raise ArchiveFormatError(
                f"Header size {declared_size} does not match file size {actual_size}"
            )
        if count > MAX_ENTRIES:
            raise ArchiveFormatError(f"Implausible entry count: {count}")

        entries: list[ArchiveEntry] = []
        name_offset = 24
        for index in range(count):
            if index == 0:
                data_offset = _read_u32(stream, 16, ">")
                data_size = _read_u32(stream, 20, ">")
            else:
                data_offset = _read_u32(stream, name_offset - 8, ">")
                data_size = _read_u32(stream, name_offset - 4, ">")

            name, name_end = _read_c_string(stream, name_offset, actual_size)
            relative_name = _safe_relative_name(name)
            data_end = data_offset + data_size
            if data_offset < 24 or data_end < data_offset or data_end > actual_size:
                raise ArchiveFormatError(
                    f"Entry {index} {name!r} has out-of-range data "
                    f"{data_offset}..{data_end} (archive size {actual_size})"
                )

            entries.append(ArchiveEntry(index, relative_name.as_posix(),
                                        data_offset, data_size))
            name_offset = name_end + 8

        return magic.decode("ascii"), entries


def _copy_and_hash(source: Path, entry: ArchiveEntry, destination: Path) -> str:
    digest = hashlib.sha256()
    remaining = entry.size
    destination.parent.mkdir(parents=True, exist_ok=True)
    with source.open("rb") as src, destination.open("xb") as dst:
        src.seek(entry.offset)
        while remaining:
            block = src.read(min(CHUNK_SIZE, remaining))
            if not block:
                raise IOError(f"Unexpected EOF while extracting {entry.name}")
            dst.write(block)
            digest.update(block)
            remaining -= len(block)
        dst.flush()
        os.fsync(dst.fileno())
    if destination.stat().st_size != entry.size:
        destination.unlink(missing_ok=True)
        raise IOError(f"Size verification failed for {entry.name}")
    return digest.hexdigest()


def import_profile(source_root: Path, output_root: Path, profile: str,
                   dry_run: bool = False) -> dict:
    archives = PROFILES[profile]
    if not dry_run:
        output_root.mkdir(parents=True, exist_ok=True)
    manifest = {
        "schema": 1,
        "profile": profile,
        "source_root": str(source_root.resolve()),
        "source_archives": [],
        "files": [],
        "summary": {"archives": 0, "entries_seen": 0, "files_staged": 0,
                    "bytes_staged": 0, "skipped_by_extension": 0},
    }

    for relative_archive in archives:
        source = source_root / relative_archive
        if not source.is_file():
            raise FileNotFoundError(f"Required archive not found: {source}")
        magic, entries = read_archive_index(source)
        archive_record = {
            "path": relative_archive,
            "magic": magic,
            "size": source.stat().st_size,
            "entry_count": len(entries),
        }
        manifest["source_archives"].append(archive_record)
        manifest["summary"]["archives"] += 1
        manifest["summary"]["entries_seen"] += len(entries)

        archive_output = output_root / (relative_archive + ".contents")
        for entry in entries:
            if Path(entry.name).suffix.lower() not in RESOURCE_EXTENSIONS:
                manifest["summary"]["skipped_by_extension"] += 1
                continue

            destination = archive_output.joinpath(*PurePosixPath(entry.name).parts)
            if destination.exists():
                raise FileExistsError(
                    f"Refusing to overwrite existing output: {destination}"
                )

            record = {
                "archive": relative_archive,
                **asdict(entry),
                "output": str(destination.relative_to(output_root)),
            }
            if not dry_run:
                record["sha256"] = _copy_and_hash(source, entry, destination)
                record["verified"] = destination.stat().st_size == entry.size
            else:
                record["sha256"] = None
                record["verified"] = None

            manifest["files"].append(record)
            manifest["summary"]["files_staged"] += 1
            manifest["summary"]["bytes_staged"] += entry.size

    manifest_path = output_root / "resource_import_manifest.json"
    if not dry_run:
        temp_path = manifest_path.with_suffix(".json.tmp")
        temp_path.write_text(json.dumps(manifest, indent=2) + "\n",
                             encoding="utf-8")
        temp_path.replace(manifest_path)
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True,
                        help="Folder containing the original PS2 ASSETS/ and MOTION/ folders")
    parser.add_argument("--output", type=Path, required=True,
                        help="Separate output folder; source archives are never modified")
    parser.add_argument("--profile", choices=sorted(PROFILES), default="fighters")
    parser.add_argument("--dry-run", action="store_true",
                        help="Validate archives and report the selection without writing files")
    args = parser.parse_args()

    try:
        result = import_profile(args.source_root, args.output, args.profile,
                                args.dry_run)
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(result["summary"], indent=2))
    if args.dry_run:
        print("Dry run: no files were written.")
    else:
        print(f"Manifest: {args.output / 'resource_import_manifest.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
