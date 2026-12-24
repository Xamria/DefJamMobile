#!/usr/bin/env python3
"""Inventory every VIF UNPACK stream in an EA EAGL model without guessing attributes.

This probe preserves command metadata and payload fingerprints. It deliberately
does not label unknown streams as skin weights; those require independent proof.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from collections import Counter
from pathlib import Path

try:
    from .resource_import import read_archive_index
    from .shps_extract import decode_refpack, ShpsFormatError
    from .ea_eagl_mesh import EaglObject, EaglFormatError, flatten_dma, parse_vif
except ImportError:  # direct execution: python tools/ea_vif_probe.py
    from resource_import import read_archive_index
    from shps_extract import decode_refpack, ShpsFormatError
    from ea_eagl_mesh import EaglObject, EaglFormatError, flatten_dma, parse_vif


def summarize_vif(vif: bytes) -> list[dict]:
    records = []
    batch_index = 0
    for command in parse_vif(vif):
        if command["kick"]:
            batch_index += 1
            continue
        if not command["unpack"]:
            continue
        start = command["payload_offset"]
        end = start + command["payload_size"]
        payload = vif[start:end]
        records.append({
            "stream_offset": command["offset"],
            "batch_index": batch_index,
            "command": command["cmd"],
            "format": command["format"],
            "count": command["count"],
            "vu_address": command["address"],
            "unsigned": command["unsigned"],
            "tops": command["tops"],
            "tops": command["tops"],
            "payload_size": len(payload),
            "payload_sha256": hashlib.sha256(payload).hexdigest(),
            "payload_prefix_hex": payload[:32].hex(),
            "payload_hex": payload.hex(),
        })
    return records


def summarize_vertex_aux(model: dict) -> dict:
    """Summarize the V4-32 stream at VU address 0x07C without naming its semantics."""
    vectors = []
    fourth_components = []
    for draw in model.get("draws", []):
        for row in draw.get("unpacks", []):
            if row.get("format") != 0x0c or row.get("vu_address") != 0x07c:
                continue
            payload = bytes.fromhex(row.get("payload_hex", ""))
            count = min(row.get("count", 0), len(payload) // 16)
            for index in range(count):
                x, y, z, fourth = struct.unpack_from("<3fI", payload, index * 16)
                vectors.append((x, y, z))
                fourth_components.append(fourth)
    finite_magnitudes = [
        (x * x + y * y + z * z) ** 0.5
        for x, y, z in vectors
        if all(map(lambda value: value == value and abs(value) != float("inf"), (x, y, z)))
    ]
    aligned = bool(fourth_components) and all(value % 7 == 0 for value in fourth_components)
    unique_values = sorted(set(fourth_components))
    return {
        "record_count": len(fourth_components),
        "unique_fourth_component_count": len(unique_values),
        "fourth_component_min": min(fourth_components) if fourth_components else None,
        "fourth_component_max": max(fourth_components) if fourth_components else None,
        "all_fourth_components_divisible_by_7": aligned,
        "candidate_palette_slot_count": len({value // 7 for value in fourth_components}) if aligned else None,
        "candidate_palette_slot_min": min(value // 7 for value in unique_values) if aligned else None,
        "candidate_palette_slot_max": max(value // 7 for value in unique_values) if aligned else None,
        "xyz_vector_magnitude_min": min(finite_magnitudes) if finite_magnitudes else None,
        "xyz_vector_magnitude_max": max(finite_magnitudes) if finite_magnitudes else None,
    }


def summarize_candidate_blend_tables(model: dict) -> list[dict]:
    """Compare pre-kick V4-32 uploads to per-vertex offsets, without assigning bones."""
    results = []
    for draw_index, draw in enumerate(model.get("draws", [])):
        rows = draw.get("unpacks", [])
        tables = [r for r in rows if r.get("format") == 0x0c
                  and r.get("vu_address") == 4 and not r.get("tops", False)]
        aux = [r for r in rows if r.get("format") == 0x0c and r.get("vu_address") == 0x7c]
        for table in tables:
            payload = bytes.fromhex(table.get("payload_hex", ""))
            count = table.get("count", 0)
            weights = [struct.unpack_from("<4f", payload, i*16)
                       for i in range(min(count, len(payload)//16))]
            offsets = []
            for row in aux:
                raw = bytes.fromhex(row.get("payload_hex", ""))
                offsets.extend(struct.unpack_from("<I", raw, i*16+12)[0]
                               for i in range(min(row.get("count", 0), len(raw)//16)))
            aligned = bool(offsets) and all(x % 7 == 0 for x in offsets)
            slots = [x//7 for x in offsets] if aligned else []
            results.append({
                "draw_index": draw_index, "table_count": count,
                "decoded_table_count": len(weights), "aux_count": len(offsets),
                "all_offsets_aligned": aligned,
                "all_slots_in_table": bool(slots) and all(x < len(weights) for x in slots),
                "slot_min": min(slots) if slots else None,
                "slot_max": max(slots) if slots else None,
                "candidate_weights": [list(w) for w in weights],
                "interpretation": "Candidate blend table only; bone indices and microcode semantics unverified."
            })
    return results


def inspect_entry(archive: Path, entry_name: str, archive_entries=None) -> dict:
    entries = archive_entries if archive_entries is not None else read_archive_index(archive)[1]
    matches = [entry for entry in entries if entry.name.lower() == entry_name.lower()]
    if len(matches) != 1:
        raise EaglFormatError(f"Expected one {entry_name!r} entry, found {len(matches)}")
    entry = matches[0]
    with archive.open("rb") as stream:
        stream.seek(entry.offset)
        raw = stream.read(entry.size)
    if len(raw) != entry.size:
        raise EaglFormatError("Archive entry is truncated")
    elf = decode_refpack(raw)[0] if raw.startswith(b"\x10\xfb") else raw
    obj = EaglObject(elf)
    models = []
    for model in obj.symbols:
        if not model.name.startswith("__Model:::"):
            continue
        m = model.value
        geometry = obj.ptr(m + 0xcc)
        if geometry is None or not 0 <= geometry < len(obj.data):
            continue
        programs = []
        seen = set()
        for part_index in range(1, 512):
            entry_ptr = obj.ptr(geometry + part_index * 4)
            if entry_ptr is None:
                break
            array = obj.ptr(entry_ptr)
            if array is None:
                continue
            for i in range(64):
                program = obj.ptr(array + i * 4)
                if program is None or (obj.word(program) >> 24) != 1:
                    break
                if not (obj.external(program + 4) or "").endswith("__EAGLMicroCode"):
                    break
                if program not in seen:
                    seen.add(program)
                    programs.append(program)
        draws = []
        for program in programs:
            at = program
            for _ in range(20000):
                if at + 8 > len(obj.data):
                    break
                word = obj.word(at)
                if word == 0 and obj.word(at + 4) == 0 and at > program:
                    break
                if (word >> 24) == 1 and at > program and (obj.external(at + 4) or "").endswith("__EAGLMicroCode") and at in seen:
                    break
                chain = None
                inline = False
                if word == 0x04000002 and obj.ptr(at + 4) is not None:
                    chain = obj.ptr(at + 4)
                    at += 8
                elif word == 0x14000004 and ((obj.word(at + 4) >> 28) & 7) in (3, 4):
                    chain = at + 4
                    inline = True
                    at += 20
                else:
                    at += 4
                if chain is None:
                    continue
                vif = flatten_dma(obj, chain, inline)
                draws.append({"program_offset": program, "dma_offset": chain,
                              "inline": inline, "unpacks": summarize_vif(vif)})
        model_record = {"name": model.name, "program_count": len(programs), "draws": draws}
        model_record["vertex_aux_summary"] = summarize_vertex_aux(model_record)
        model_record["candidate_blend_tables"] = summarize_candidate_blend_tables(model_record)
        models.append(model_record)
    return {"schema": 1, "archive": archive.name, "entry": entry.name, "models": models}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--entry", default="V2CP_120_0001_C.o")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        if not args.archive.is_file():
            raise FileNotFoundError(args.archive)
        result = inspect_entry(args.archive, args.entry)
        if args.output.exists():
            raise FileExistsError(f"Refusing to overwrite {args.output}")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, ShpsFormatError, struct.error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    totals = Counter(row["format"] for model in result["models"] for draw in model["draws"] for row in draw["unpacks"])
    print(json.dumps({"models": len(result["models"]), "unpack_format_counts": dict(sorted(totals.items()))}, indent=2))
    print(f"VIF inventory: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
