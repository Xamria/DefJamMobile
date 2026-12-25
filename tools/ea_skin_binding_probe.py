#!/usr/bin/env python3
"""Measure real EAGL VIF palette slots and candidate weight rows.

The output intentionally omits bone assignments because the sampled VIF streams
do not expose joint IDs in the slot/weight rows decoded so far.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

try:
    from .ea_eagl_mesh import EaglFormatError, EaglObject, decode_model
    from .ea_model_probe import probe_elf_object
    from .resource_import import read_archive_index
    from .shps_extract import ShpsFormatError, decode_refpack
except ImportError:
    from ea_eagl_mesh import EaglFormatError, EaglObject, decode_model
    from ea_model_probe import probe_elf_object
    from resource_import import read_archive_index
    from shps_extract import ShpsFormatError, decode_refpack


def probe_skin_binding(archive: Path, entry_name: str) -> dict[str, Any]:
    _, entries = read_archive_index(archive)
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
    for symbol in obj.symbols:
        if symbol.name.startswith("__Model:::"):
            mesh, _ = decode_model(obj, symbol)
            models.append((mesh, symbol))
    if not models:
        raise EaglFormatError("No __Model symbols found")
    mesh, model_symbol = max(models, key=lambda item: len(item[0].indices))
    skeleton = probe_elf_object(elf)
    bone_count = (
        skeleton.get("bone_table", {}).get("record_count")
        if skeleton.get("bone_table", {}).get("status") == "verified"
        else None
    )

    by_slot: dict[int, dict[str, Any]] = {}
    for offset, weights in zip(mesh.vu_matrix_offsets, mesh.candidate_blend_weights):
        if offset == 0xffffffff or offset % 7:
            continue
        slot = offset // 7
        record = by_slot.setdefault(slot, {
            "vertex_count": 0,
            "weight_rows": set(),
            "all_rows_finite": True,
            "all_rows_normalized": True,
            "active_component_counts": set(),
        })
        values = tuple(float(value) for value in weights)
        record["vertex_count"] += 1
        record["weight_rows"].add(values)
        record["all_rows_finite"] &= all(math.isfinite(value) for value in values)
        record["all_rows_normalized"] &= (
            all(math.isfinite(value) and value >= 0 for value in values)
            and abs(sum(values) - 1.0) <= 1e-4
        )
        record["active_component_counts"].add(sum(value > 1e-5 for value in values))

    slots = []
    for slot, record in sorted(by_slot.items()):
        slots.append({
            "slot": slot,
            "vertex_count": record["vertex_count"],
            "unique_candidate_weight_rows": [
                list(row) for row in sorted(record["weight_rows"])
            ],
            "all_rows_finite": record["all_rows_finite"],
            "all_rows_normalized": record["all_rows_normalized"],
            "active_component_counts": sorted(record["active_component_counts"]),
        })

    slot_to_bone = None
    return {
        "schema": 1,
        "archive": archive.name,
        "entry": entry.name,
        "model": model_symbol.name,
        "vertices": len(mesh.positions),
        "triangles": len(mesh.indices) // 3,
        "verified_bone_count": bone_count,
        "candidate_hierarchy_status": skeleton.get("candidate_hierarchy", {}).get("status"),
        "palette_slot_count": len(slots),
        "palette_slot_min": min(by_slot) if by_slot else None,
        "palette_slot_max": max(by_slot) if by_slot else None,
        "palette_slots_exceed_bone_count": (
            [slot for slot in by_slot if bone_count is not None and slot >= bone_count]
        ),
        "slots": slots,
        "slot_to_bone": slot_to_bone,
        "binding_status": "unresolved_joint_ids",
        "interpretation_boundary": (
            "Fourth VIF auxiliary words select 7-qword slots and V4 rows are "
            "finite normalized candidate weights in these samples. The joint "
            "IDs represented by those weights are not established."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--entry", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = probe_skin_binding(args.archive, args.entry)
        if args.output.exists():
            raise FileExistsError(f"Refusing to overwrite {args.output}")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, EaglFormatError, ShpsFormatError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({
        "entry": result["entry"],
        "bone_count": result["verified_bone_count"],
        "palette_slot_count": result["palette_slot_count"],
        "binding_status": result["binding_status"],
        "report": str(args.output),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
