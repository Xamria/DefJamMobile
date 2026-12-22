#!/usr/bin/env python3
"""Inspect RefPack-wrapped EA EAGL model objects without guessing mesh layouts.

The tool validates the ELF32/MIPS relocatable-object envelope, exports its
.data section, and records bone/skeleton/model/material symbols and relocations.
It does not claim to decode vertex streams or emit a mesh.
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path
from typing import Any

try:
    from .shps_extract import decode_refpack, ShpsFormatError
except ImportError:  # direct execution: python tools/ea_model_inspect.py
    from shps_extract import decode_refpack, ShpsFormatError


class ModelFormatError(ValueError):
    """Malformed RefPack-wrapped EAGL model object."""


def _cstring(data: bytes, offset: int) -> str:
    if offset < 0 or offset >= len(data):
        raise ModelFormatError(f"String offset out of bounds: {offset}")
    end = data.find(b"\\0", offset)
    if end < 0:
        raise ModelFormatError("Unterminated ELF string")
    return data[offset:end].decode("utf-8", errors="replace")


def parse_elf_object(data: bytes) -> dict[str, Any]:
    if len(data) < 52 or data[:4] != b"\\x7fELF":
        raise ModelFormatError("Decoded object is not ELF")
    if data[4] != 1 or data[5] != 1 or data[6] != 1:
        raise ModelFormatError("Only ELF32 little-endian version-1 objects are supported")

    elf_type, machine = struct.unpack_from("<HH", data, 16)
    if elf_type != 1 or machine != 8:
        raise ModelFormatError(
            f"Expected MIPS ET_REL object (type=1,machine=8), got {elf_type},{machine}"
        )

    section_offset = struct.unpack_from("<I", data, 32)[0]
    section_entry_size, section_count, string_index = struct.unpack_from("<HHH", data, 46)
    if section_entry_size < 40 or section_count == 0 or string_index >= section_count:
        raise ModelFormatError("Invalid ELF section table dimensions")
    section_end = section_offset + section_entry_size * section_count
    if section_offset < 52 or section_end > len(data):
        raise ModelFormatError("ELF section table is out of bounds")

    raw_sections = []
    for index in range(section_count):
        pos = section_offset + index * section_entry_size
        name, kind, flags, address, offset, size, link, info, alignment, entry_size = (
            struct.unpack_from("<IIIIIIIIII", data, pos)
        )
        if kind != 8 and size and (offset > len(data) or offset + size > len(data)):
            raise ModelFormatError(f"Section {index} data is out of bounds")
        raw_sections.append({
            "index": index, "name_offset": name, "type": kind, "flags": flags,
            "address": address, "offset": offset, "size": size, "link": link,
            "info": info, "alignment": alignment, "entry_size": entry_size,
        })

    name_section = raw_sections[string_index]
    if name_section["type"] != 3:
        raise ModelFormatError("ELF section-name table is not a string table")
    names = data[name_section["offset"]:name_section["offset"] + name_section["size"]]
    for section in raw_sections:
        section["name"] = _cstring(names, section["name_offset"]) if section["name_offset"] else ""

    symbols: list[dict[str, Any]] = []
    symbols_by_section: dict[int, list[dict[str, Any]]] = {}
    for section in raw_sections:
        if section["type"] != 2:
            continue
        entry_size = section["entry_size"] or 16
        if entry_size < 16 or section["size"] % entry_size:
            raise ModelFormatError(f"Invalid symbol table: {section['name']}")
        if section["link"] >= section_count or raw_sections[section["link"]]["type"] != 3:
            raise ModelFormatError(f"Invalid symbol string table link: {section['name']}")
        string_section = raw_sections[section["link"]]
        strings = data[string_section["offset"]:string_section["offset"] + string_section["size"]]
        table_symbols = []
        for pos in range(section["offset"], section["offset"] + section["size"], entry_size):
            name_offset, value, size = struct.unpack_from("<III", data, pos)
            info, other, section_index = struct.unpack_from("<BBH", data, pos + 12)
            symbol = {
                "name": _cstring(strings, name_offset) if name_offset else "",
                "value": value, "size": size, "info": info,
                "other": other, "section_index": section_index,
            }
            if symbol["name"]:
                symbols.append(symbol)
            table_symbols.append(symbol)
        symbols_by_section[section["index"]] = table_symbols

    relocations = []
    for section in raw_sections:
        if section["type"] not in (4, 9):
            continue
        entry_size = section["entry_size"] or (12 if section["type"] == 4 else 8)
        expected_size = 12 if section["type"] == 4 else 8
        if entry_size < expected_size or section["size"] % entry_size:
            raise ModelFormatError(f"Invalid relocation table: {section['name']}")
        linked_symbols = symbols_by_section.get(section["link"])
        if linked_symbols is None:
            raise ModelFormatError(f"Relocation table has no valid symbol table: {section['name']}")
        for pos in range(section["offset"], section["offset"] + section["size"], entry_size):
            target_offset, info = struct.unpack_from("<II", data, pos)
            symbol_index, relocation_type = info >> 8, info & 0xFF
            symbol = linked_symbols[symbol_index] if symbol_index < len(linked_symbols) else None
            record = {
                "section": section["name"], "offset": target_offset,
                "symbol_index": symbol_index, "type": relocation_type,
                "symbol": symbol["name"] if symbol else None,
            }
            if section["type"] == 4:
                record["addend"] = struct.unpack_from("<i", data, pos + 8)[0]
            relocations.append(record)

    bones = [item for item in symbols if item["name"].startswith("__Bone:::")]
    skeletons = [item for item in symbols if item["name"].startswith("__Skeleton:::")]
    models = [item for item in symbols if item["name"].startswith("__Model:::")]
    bounds = [item for item in symbols if item["name"].startswith("__BBOX:::")]
    shapes = [item for item in symbols if item["name"].startswith("__EAGL::TAR:::")]
    primitive_states = [item for item in symbols if item["name"].startswith("__EAGL::GeoPrimState:::")]
    morphs = [item for item in symbols if item["name"].startswith("__Morph:::")]
    microcode = [item for item in symbols if "MicroCode" in item["name"]]

    data_section = next((item for item in raw_sections if item["name"] == ".data"), None)
    exported_data = (
        data[data_section["offset"]:data_section["offset"] + data_section["size"]]
        if data_section else b""
    )
    return {
        "elf_class": 32, "endianness": "little", "type": elf_type,
        "machine": machine, "flags": struct.unpack_from("<I", data, 36)[0],
        "sections": [
            {key: section[key] for key in ("index", "name", "type", "offset", "size", "alignment", "entry_size")}
            for section in raw_sections
        ],
        "symbols": symbols,
        "relocations": relocations,
        "summary": {
            "bone_count": len(bones), "skeleton_count": len(skeletons),
            "model_count": len(models), "bbox_count": len(bounds),
            "texture_shape_count": len(shapes),
            "primitive_state_count": len(primitive_states),
            "morph_count": len(morphs), "microcode_count": len(microcode),
            "relocation_count": len(relocations),
            "data_section_size": len(exported_data),
        },
        "data_section": exported_data,
    }


def inspect_model(input_path: Path, output_dir: Path) -> dict[str, Any]:
    raw = input_path.read_bytes()
    try:
        decoded, consumed, trailing = decode_refpack(raw)
    except ShpsFormatError as exc:
        raise ModelFormatError(f"{input_path}: {exc}") from exc
    parsed = parse_elf_object(decoded)

    if output_dir.exists():
        raise FileExistsError(f"Refusing to overwrite existing output: {output_dir}")
    output_dir.mkdir(parents=True)
    data_path = output_dir / "model_data.bin"
    data_path.write_bytes(parsed.pop("data_section"))
    manifest = {
        "schema": 1,
        "source": input_path.name,
        "compressed_size": len(raw),
        "decoded_size": len(decoded),
        "refpack_bytes_consumed": consumed,
        "refpack_trailing_bytes": trailing,
        "summary": parsed["summary"],
        "sections": parsed["sections"],
        "symbols": parsed["symbols"],
        "relocations": parsed["relocations"],
        "data_section_file": data_path.name,
    }
    (output_dir / "ea_model_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\\n",
        encoding="utf-8",
    )
    (output_dir / "model.elf").write_bytes(decoded)
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="RefPack-wrapped EAGL .o object")
    parser.add_argument("output", type=Path, help="New output directory (must not exist)")
    args = parser.parse_args()
    try:
        result = inspect_model(args.input, args.output)
    except (OSError, ModelFormatError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result["summary"], indent=2))
    print(f"Manifest: {args.output / 'ea_model_manifest.json'}")
    print("Geometry decoding is not implemented; model_data.bin is the raw ELF .data section.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
