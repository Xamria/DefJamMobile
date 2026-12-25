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
        if not draw.get("dma_provenance", {}).get("matches_existing_stream", False):
            continue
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
    """Resolve per-batch auxiliary offsets to candidate V4-32 table rows."""
    results = []
    for draw_index, draw in enumerate(model.get("draws", [])):
        if not draw.get("dma_provenance", {}).get("matches_existing_stream", False):
            continue
        rows = draw.get("unpacks", [])
        tables = [r for r in rows if r.get("format") == 0x0c
                  and r.get("vu_address") == 4 and not r.get("tops", False)]
        aux = [r for r in rows if r.get("format") == 0x0c and r.get("vu_address") == 0x7c]
        table_events = sorted(
            tables,
            key=lambda row: (row.get("batch_index", 0), row.get("stream_offset", 0)),
        )
        aux_by_batch: dict[int, list[dict]] = {}
        for row in aux:
            aux_by_batch.setdefault(row.get("batch_index", 0), []).append(row)

        for batch_index, aux_rows in sorted(aux_by_batch.items()):
            applicable = [
                row for row in table_events
                if row.get("batch_index", 0) <= batch_index
            ]
            table = applicable[-1] if applicable else None
            table_payload = bytes.fromhex(table.get("payload_hex", "")) if table else b""
            table_count = min(
                table.get("count", 0), len(table_payload) // 16
            ) if table else 0
            candidate_rows = [
                list(struct.unpack_from("<4f", table_payload, index * 16))
                for index in range(table_count)
            ]
            references = []
            for aux_row in sorted(
                aux_rows,
                key=lambda row: row.get("stream_offset", 0),
            ):
                payload = bytes.fromhex(aux_row.get("payload_hex", ""))
                count = min(aux_row.get("count", 0), len(payload) // 16)
                for vertex_index in range(count):
                    offset = struct.unpack_from("<I", payload, vertex_index * 16 + 12)[0]
                    aligned = offset % 7 == 0
                    slot = offset // 7 if aligned else None
                    table_index = (
                        slot if slot is not None and slot < table_count else None
                    )
                    references.append({
                        "vertex_aux_stream_offset": aux_row.get("stream_offset"),
                        "vertex_aux_payload_offset": (
                            aux_row.get("stream_offset", 0) + 4 + vertex_index * 16 + 12
                        ),
                        "vertex_index_in_command": vertex_index,
                        "matrix_offset_qwords": offset,
                        "matrix_offset_stride_qwords": 7,
                        "candidate_slot": slot,
                        "candidate_table_row": table_index,
                        "candidate_table_values": (
                            candidate_rows[table_index] if table_index is not None else None
                        ),
                    })
            aligned = bool(references) and all(
                row["candidate_slot"] is not None for row in references
            )
            bounded = bool(references) and all(
                row["candidate_table_row"] is not None for row in references
            )
            slots = [
                row["candidate_slot"] for row in references
                if row["candidate_slot"] is not None
            ]
            results.append({
                "draw_index": draw_index,
                "batch_index": batch_index,
                "table_stream_offset": table.get("stream_offset") if table else None,
                "table_batch_index": table.get("batch_index", 0) if table else None,
                "table_count": table_count,
                "decoded_table_count": len(candidate_rows),
                "aux_count": len(references),
                "all_offsets_aligned": aligned,
                "all_slots_in_table": bounded,
                "slot_min": min(slots) if slots else None,
                "slot_max": max(slots) if slots else None,
                "candidate_table_rows": candidate_rows,
                "vertex_references": references,
                "interpretation": (
                    "The 7-qword auxiliary offset indexes a bounded row in the "
                    "latest applicable V4-32 table in these streams. The table's "
                    "role as skin weights and all bone/joint identities remain "
                    "unverified."
                ),
            })
    return results


def inspect_entry(archive: Path, entry_name: str, archive_entries=None, command_trace=False) -> dict:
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
                draw = {"program_offset": program, "dma_offset": chain,
                        "inline": inline, "unpacks": summarize_vif(vif)}
                if command_trace:
                    try:
                        from .ea_vif_command_trace import trace
                    except ImportError:
                        from ea_vif_command_trace import trace
                    draw["command_trace"] = trace(vif)

                try:
                    from .ea_dma_provenance import trace_dma, locate
                except ImportError:
                    from ea_dma_provenance import trace_dma, locate
                try:
                    traced, spans = trace_dma(obj, chain, inline)
                    draw["dma_provenance"] = {
                        "matches_existing_stream": traced == vif,
                        "spans": [vars(span) for span in spans],
                        "command_sources": [
                            {"stream_offset": row["offset"],
                             "source_and_tag": locate(spans, row["offset"])}
                            for row in parse_vif(vif)
                        ] if traced == vif else [],
                    }
                except ValueError as exc:
                    draw["dma_provenance"] = {
                        "error": str(exc),
                        "chain_offset": chain,
                        "first_tag_word": obj.word(chain),
                        "first_tag_address_word": obj.word(chain + 4),
                        "first_tag_relocation": obj.ptr(chain + 4),
                        "first_tag_external": obj.external(chain + 4),
                        "data_size": len(obj.data),
                    }

                draws.append(draw)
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
    parser.add_argument("--command-trace", action="store_true")
    args = parser.parse_args()
    try:
        if not args.archive.is_file():
            raise FileNotFoundError(args.archive)
        result = inspect_entry(args.archive, args.entry, command_trace=args.command_trace)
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
