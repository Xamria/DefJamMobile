#!/usr/bin/env python3
"""Decode Def Jam RefPack-wrapped SHPS files and safely extract PL blocks.

This implements the validated SHPS directory layout from Stage 02 PASS73/74/76.
It does not pretend that PL payloads are PNGs: blocks are preserved byte-for-byte
for the later PS2 texture decoder. Input files are never modified.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
from pathlib import Path
from typing import Any

MAX_OUTPUT = 64 * 1024 * 1024
MAX_DIRECTORY_ENTRIES = 10_000
SHPS_MAGIC = b"SHPS"
SHPS_DIRECTORY_ID = b"G359"
EAGL_OFFSET_IN_PL = 1056
EA_OLD_SHAPE_HEADER_SIZE = 16
EA_PALETTE_ENTRY_TYPES = {33, 34, 35, 36, 41, 42, 44, 45, 46, 47, 48, 49, 50, 51, 58, 59}


class ShpsFormatError(ValueError):
    """Malformed RefPack or SHPS input."""


def decode_refpack(data: bytes, max_output: int = MAX_OUTPUT) -> tuple[bytes, int, int]:
    if len(data) < 6 or data[:2] != b"\x10\xfb":
        raise ShpsFormatError("Not a 10FB RefPack stream")
    expected = int.from_bytes(data[2:5], "big")
    if expected <= 0 or expected > max_output:
        raise ShpsFormatError(f"Invalid or excessive decoded size: {expected}")

    src = 5
    out = bytearray()
    ended = False

    def take_literals(count: int) -> None:
        nonlocal src
        if src + count > len(data):
            raise ShpsFormatError("Literal run exceeds input")
        if len(out) + count > expected:
            raise ShpsFormatError("Output exceeds declared size")
        out.extend(data[src:src + count])
        src += count

    while src < len(data):
        cmd = data[src]
        src += 1
        if cmd < 0x80:
            if src >= len(data):
                raise ShpsFormatError("Truncated short-copy command")
            b1 = data[src]
            src += 1
            literals = cmd & 3
            length = ((cmd & 0x1c) >> 2) + 3
            distance = (((cmd & 0x60) << 3) | b1) + 1
        elif cmd < 0xc0:
            if src + 2 > len(data):
                raise ShpsFormatError("Truncated medium-copy command")
            b1, b2 = data[src], data[src + 1]
            src += 2
            literals = (b1 >> 6) & 3
            length = (cmd & 0x3f) + 4
            distance = (((b1 & 0x3f) << 8) | b2) + 1
        elif cmd < 0xe0:
            if src + 3 > len(data):
                raise ShpsFormatError("Truncated long-copy command")
            b1, b2, b3 = data[src], data[src + 1], data[src + 2]
            src += 3
            literals = cmd & 3
            length = (((cmd & 0x0c) << 6) | b3) + 5
            distance = (((cmd & 0x10) << 12) | (b1 << 8) | b2) + 1
        elif cmd < 0xfc:
            take_literals(((cmd & 0x1f) * 4) + 4)
            continue
        else:
            take_literals(cmd & 3)
            ended = True
            break

        take_literals(literals)
        if distance > len(out):
            raise ShpsFormatError("Back-reference before output start")
        if len(out) + length > expected:
            raise ShpsFormatError("Back-reference exceeds declared output size")
        for _ in range(length):
            out.append(out[-distance])

    if not ended:
        raise ShpsFormatError("RefPack end marker not found")
    if len(out) != expected:
        raise ShpsFormatError(f"Decoded size mismatch: {len(out)} != {expected}")
    return bytes(out), src, len(data) - src


def parse_shps_entries(data: bytes) -> list[dict[str, Any]]:
    """Parse every 8-byte SHPS directory record (directory begins at 0x10)."""
    if (len(data) < 16 or data[:4] != SHPS_MAGIC
            or data[12:16] != SHPS_DIRECTORY_ID):
        raise ShpsFormatError("Decoded data does not have a valid SHPS/G359 header")

    declared_size, count = struct.unpack_from("<II", data, 4)
    if declared_size != len(data):
        raise ShpsFormatError(
            f"SHPS declared size {declared_size} does not match {len(data)}"
        )
    if count > MAX_DIRECTORY_ENTRIES:
        raise ShpsFormatError(f"Implausible SHPS directory count: {count}")
    directory_end = 16 + count * 8
    if directory_end > len(data):
        raise ShpsFormatError("SHPS directory extends beyond decoded data")

    entries: list[dict[str, Any]] = []
    for index in range(count):
        pos = 16 + index * 8
        raw_name = data[pos:pos + 4]
        try:
            name = raw_name.decode("ascii")
        except UnicodeDecodeError as exc:
            raise ShpsFormatError(f"Non-ASCII directory name at entry {index}") from exc
        offset = struct.unpack_from("<I", data, pos + 4)[0]
        entries.append({"index": index, "name": name, "offset": offset})

    entries.sort(key=lambda item: item["offset"])
    previous_offset = -1
    for index, entry in enumerate(entries):
        start = entry["offset"]
        end = entries[index + 1]["offset"] if index + 1 < len(entries) else len(data)
        if start < directory_end or start <= previous_offset or start >= end or end > len(data):
            raise ShpsFormatError(
                f"Invalid {entry['name']} block bounds: {start}..{end}"
            )
        entry["end"] = end
        entry["size"] = end - start
        previous_offset = start
    return entries


def parse_shps_directory(data: bytes) -> list[dict[str, Any]]:
    """Return PL directory entries while retaining full-directory validation."""
    entries = parse_shps_entries(data)
    pl_entries = [
        item for item in entries
        if len(item["name"]) == 4
        and item["name"].startswith("pl")
        and item["name"][2:].isdigit()
    ]
    seen_names: set[str] = set()
    for entry in pl_entries:
        if entry["name"] in seen_names:
            raise ShpsFormatError(f"Duplicate PL directory name: {entry['name']}")
        seen_names.add(entry["name"])
    return pl_entries


def parse_ea_old_shape_entry(data: bytes) -> dict[str, Any] | None:
    """Read a bounded 16-byte EA old-shape entry header without decoding pixels."""
    if len(data) < EA_OLD_SHAPE_HEADER_SIZE:
        return None
    entry_type = data[0]
    declared_size = int.from_bytes(data[1:4], "little")
    if declared_size < EA_OLD_SHAPE_HEADER_SIZE or declared_size > len(data):
        return None
    width, height = struct.unpack_from("<HH", data, 4)
    return {
        "entry_type": entry_type,
        "entry_type_hex": f"0x{entry_type:02X}",
        "declared_block_size": declared_size,
        "header_size": EA_OLD_SHAPE_HEADER_SIZE,
        "width": width,
        "height": height,
        "data_size": declared_size - EA_OLD_SHAPE_HEADER_SIZE,
        "trailing_size": len(data) - declared_size,
        "is_palette_entry": entry_type in EA_PALETTE_ENTRY_TYPES,
    }


def extract_shps(input_path: Path, output_dir: Path) -> dict[str, Any]:
    if not input_path.is_file():
        raise FileNotFoundError(input_path)
    raw = input_path.read_bytes()
    decoded, consumed, trailing = decode_refpack(raw)
    if (decoded[:4] != SHPS_MAGIC or decoded[12:16] != SHPS_DIRECTORY_ID):
        raise ShpsFormatError("RefPack stream decoded successfully but is not a valid SHPS/G359 container")
    blocks = parse_shps_directory(decoded)

    decoded_path = output_dir / (input_path.stem + ".shps")
    block_dir = output_dir / (input_path.stem + "_pl")
    manifest_path = output_dir / "shps_extract_manifest.json"
    # Preflight every fixed output before writing any data, so a collision
    # cannot leave a partially-created extraction behind.
    for target in (decoded_path, block_dir, manifest_path):
        if target.exists():
            raise FileExistsError(f"Refusing to overwrite existing output: {target}")
    output_dir.mkdir(parents=True, exist_ok=True)
    decoded_path.write_bytes(decoded)
    block_dir.mkdir(exist_ok=False)
    records = []
    for block in blocks:
        payload = decoded[block["offset"]:block["end"]]
        target = block_dir / f'{block["name"]}.bin'
        with target.open("xb") as stream:
            stream.write(payload)
        record = {
            **block,
            "file": target.relative_to(output_dir).as_posix(),
            "sha256": hashlib.sha256(payload).hexdigest(),
        }
        # PASS38/PASS76 consistently locate the EAGL runtime-texture
        # attachment at +0x420 within each PL block (3,386/3,386 blocks).
        # Preserve it separately; its contents are metadata/attachment data,
        # not decoded pixel bytes.
        if (len(payload) >= EAGL_OFFSET_IN_PL + 4
                and payload[EAGL_OFFSET_IN_PL:EAGL_OFFSET_IN_PL + 4] == b"EAGL"):
            pre_eagl = payload[:EAGL_OFFSET_IN_PL]
            pre_eagl_path = block_dir / f'{block["name"]}.pre_eagl.bin'
            with pre_eagl_path.open("xb") as stream:
                stream.write(pre_eagl)
            record["pre_eagl_region"] = {
                "size": len(pre_eagl),
                "file": pre_eagl_path.relative_to(output_dir).as_posix(),
                "sha256": hashlib.sha256(pre_eagl).hexdigest(),
            }
            ea_entry = parse_ea_old_shape_entry(pre_eagl)
            if ea_entry is not None:
                record["ea_entry"] = ea_entry
                if ea_entry["is_palette_entry"]:
                    palette_data = pre_eagl[
                        EA_OLD_SHAPE_HEADER_SIZE:ea_entry["declared_block_size"]
                    ]
                    palette_path = block_dir / f'{block["name"]}.palette.bin'
                    with palette_path.open("xb") as stream:
                        stream.write(palette_data)
                    record["palette_data"] = {
                        "size": len(palette_data),
                        "file": palette_path.relative_to(output_dir).as_posix(),
                        "sha256": hashlib.sha256(palette_data).hexdigest(),
                    }
                else:
                    record["palette_data"] = None
            else:
                record["ea_entry"] = None
                record["palette_data"] = None
            attachment = payload[EAGL_OFFSET_IN_PL:]
            attachment_path = block_dir / f'{block["name"]}.eagl.bin'
            with attachment_path.open("xb") as stream:
                stream.write(attachment)
            record["eagl"] = {
                "offset_in_pl": EAGL_OFFSET_IN_PL,
                "size": len(attachment),
                "signature": "EAGL",
                "file": attachment_path.relative_to(output_dir).as_posix(),
                "sha256": hashlib.sha256(attachment).hexdigest(),
            }
        else:
            record["pre_eagl_region"] = None
            record["ea_entry"] = None
            record["palette_data"] = None
            record["eagl"] = None
        records.append(record)

    manifest = {
        "schema": 3,
        "source": str(input_path),
        "source_size": len(raw),
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "refpack": {
            "declared_decoded_size": int.from_bytes(raw[2:5], "big"),
            "decoded_size": len(decoded),
            "consumed": consumed,
            "trailing": trailing,
        },
        "shps": {
            "declared_size": len(decoded),
            "directory_entry_count": struct.unpack_from("<I", decoded, 8)[0],
            "pl_block_count": len(records),
            "decoded_file": decoded_path.name,
        },
        "pl_blocks": records,
        "note": "PL blocks and pre-EAGL regions are preserved raw. Recognized EA palette chunks are additionally split from their 16-byte entry headers; no image pixels are decoded by this stage.",
    }
    with manifest_path.open("x", encoding="utf-8") as stream:
        json.dump(manifest, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
    return manifest


def extract_tree(input_root: Path, output_root: Path) -> dict[str, Any]:
    """Batch-extract every SSH file while preserving relative paths."""
    if not input_root.is_dir():
        raise NotADirectoryError(input_root)
    summary_path = output_root / "shps_batch_manifest.json"
    if summary_path.exists():
        raise FileExistsError(f"Refusing to overwrite {summary_path}")
    sources = sorted(
        set(input_root.rglob("*.ssh")) | set(input_root.rglob("*.SSH"))
    )
    summary: dict[str, Any] = {
        "schema": 1,
        "input_root": str(input_root),
        "output_root": str(output_root),
        "files_seen": len(sources),
        "files_extracted": 0,
        "errors": [],
        "results": [],
    }
    for source in sources:
        relative = source.relative_to(input_root)
        destination = output_root / relative.parent / relative.stem
        try:
            result = extract_shps(source, destination)
            summary["files_extracted"] += 1
            summary["results"].append({
                "source": relative.as_posix(),
                "output": destination.as_posix(),
                "pl_block_count": result["shps"]["pl_block_count"],
            })
        except Exception as exc:
            summary["errors"].append({
                "source": relative.as_posix(),
                "error": str(exc),
            })
    output_root.mkdir(parents=True, exist_ok=True)
    with summary_path.open("x", encoding="utf-8") as stream:
        json.dump(summary, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path,
                        help="RefPack-compressed .ssh file or directory tree")
    parser.add_argument("output", type=Path,
                        help="Separate output directory; existing files are not overwritten")
    args = parser.parse_args()
    if args.input.is_dir():
        result = extract_tree(args.input, args.output)
        print(json.dumps({
            "files_seen": result["files_seen"],
            "files_extracted": result["files_extracted"],
            "errors": len(result["errors"]),
        }, ensure_ascii=False, indent=2))
        print(f"Batch manifest: {args.output / 'shps_batch_manifest.json'}")
        return 1 if result["errors"] else 0
    result = extract_shps(args.input, args.output)
    print(json.dumps(result["shps"], ensure_ascii=False, indent=2))
    print(f"Manifest: {args.output / 'shps_extract_manifest.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
