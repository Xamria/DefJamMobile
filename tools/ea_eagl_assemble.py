#!/usr/bin/env python3
"""Assemble aligned V2CM EAGL component meshes into one static fighter GLB."""
from __future__ import annotations

import argparse
import json
import math
import struct
from pathlib import Path

try:
    from .ea_eagl_mesh import Mesh, write_glb
except ImportError:  # direct execution: python tools/ea_eagl_assemble.py
    from ea_eagl_mesh import Mesh, write_glb


def read_glb(path: Path) -> Mesh:
    raw = path.read_bytes()
    if len(raw) < 20:
        raise ValueError(f"Truncated GLB: {path}")
    magic, version, total = struct.unpack_from("<4sII", raw, 0)
    if magic != b"glTF" or version != 2 or total != len(raw):
        raise ValueError(f"Invalid GLB header: {path}")
    offset = 12
    document = None
    binary = None
    while offset + 8 <= len(raw):
        size, kind = struct.unpack_from("<I4s", raw, offset)
        offset += 8
        chunk = raw[offset:offset + size]
        if len(chunk) != size:
            raise ValueError(f"Truncated GLB chunk: {path}")
        if kind == b"JSON":
            document = json.loads(chunk.decode("utf-8"))
        elif kind == b"BIN\0":
            binary = chunk
        offset += size
    if document is None or binary is None:
        raise ValueError(f"GLB is missing JSON or BIN chunk: {path}")
    primitives = [p for m in document.get("meshes", []) for p in m.get("primitives", [])]
    if len(primitives) != 1:
        raise ValueError(f"Expected one mesh primitive in {path}, found {len(primitives)}")
    primitive = primitives[0]

    def read_accessor(index: int, width: int, fmt: str):
        accessor = document["accessors"][index]
        view = document["bufferViews"][accessor["bufferView"]]
        start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
        count = accessor["count"]
        values = struct.unpack_from("<" + fmt * (count * width), binary, start)
        return [tuple(values[i * width:(i + 1) * width]) for i in range(count)]

    attrs = primitive["attributes"]
    positions = read_accessor(attrs["POSITION"], 3, "f")
    normals = read_accessor(attrs["NORMAL"], 3, "f") if "NORMAL" in attrs else []
    uvs = read_accessor(attrs["TEXCOORD_0"], 2, "f") if "TEXCOORD_0" in attrs else []
    vu_matrix_offsets = ([row[0] for row in read_accessor(attrs["_EA_VU_MATRIX_OFFSET"], 1, "I")]
                         if "_EA_VU_MATRIX_OFFSET" in attrs else [0xffffffff] * len(positions))
    blend_weights = (read_accessor(attrs["_EA_CANDIDATE_BLEND_WEIGHTS"], 4, "f")
                     if "_EA_CANDIDATE_BLEND_WEIGHTS" in attrs else [(0.0, 0.0, 0.0, 0.0)] * len(positions))
    if len(blend_weights) != len(positions):
        raise ValueError(f"Blend attribute count mismatch in {path}")
    index_accessor = document["accessors"][primitive["indices"]]
    index_view = document["bufferViews"][index_accessor["bufferView"]]
    start = index_view.get("byteOffset", 0) + index_accessor.get("byteOffset", 0)
    indices = list(struct.unpack_from("<" + "I" * index_accessor["count"], binary, start))
    if not normals:
        normals = [(0.0, 0.0, 0.0)] * len(positions)
    if not uvs:
        uvs = [(0.0, 0.0)] * len(positions)
    if len(normals) != len(positions) or len(uvs) != len(positions) or len(vu_matrix_offsets) != len(positions):
        raise ValueError(f"Vertex attribute counts do not match in {path}")
    if any(i >= len(positions) for i in indices):
        raise ValueError(f"Index outside vertex buffer in {path}")
    return Mesh(positions=positions, normals=normals, uvs=uvs, vu_matrix_offsets=vu_matrix_offsets, candidate_blend_weights=blend_weights, indices=indices, draws=1, parts=1)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--part", type=Path, action="append", required=True,
                        help="Input GLB component; repeat in assembly order")
    args = parser.parse_args()
    combined = Mesh()
    records = []
    for path in args.part:
        component = read_glb(path)
        base = len(combined.positions)
        combined.positions.extend(component.positions)
        combined.normals.extend(component.normals)
        combined.uvs.extend(component.uvs)
        combined.vu_matrix_offsets.extend(component.vu_matrix_offsets)
        combined.candidate_blend_weights.extend(component.candidate_blend_weights)
        combined.colors.extend([(1.0, 1.0, 1.0, 1.0)] * len(component.positions))
        combined.indices.extend(base + i for i in component.indices)
        combined.draws += component.draws
        combined.parts += component.parts
        records.append({
            "file": path.name,
            "vertices": len(component.positions),
            "triangles": len(component.indices) // 3
        })
    if not combined.positions or not combined.indices:
        raise ValueError("No triangle geometry was assembled")
    write_glb(args.output, combined, "DefJam_DefaultMale_TPose")
    mins = [min(p[i] for p in combined.positions) for i in range(3)]
    maxs = [max(p[i] for p in combined.positions) for i in range(3)]
    summary = {
        "schema": 1,
        "model": "DefJam_DefaultMale_TPose",
        "components": records,
        "vertices": len(combined.positions),
        "triangles": len(combined.indices) // 3,
        "source_normal_vertices": sum(1 for n in combined.normals if sum(v * v for v in n) > 1e-8),
        "vu_matrix_offset_vertices": sum(1 for v in combined.vu_matrix_offsets if v != 0xffffffff),
        "vu_matrix_palette_slots": len({v // 7 for v in combined.vu_matrix_offsets if v != 0xffffffff and v % 7 == 0}) if combined.vu_matrix_offsets and all(v == 0xffffffff or v % 7 == 0 for v in combined.vu_matrix_offsets) else None,
        "vu_matrix_offset_stride_qwords": 7 if combined.vu_matrix_offsets and all(v == 0xffffffff or v % 7 == 0 for v in combined.vu_matrix_offsets) else None,
        "bounds_min": mins,
        "bounds_max": maxs,
        "note": "Static assembled T-pose from original V2CM PS2 mesh components; skin weights, texture pixels and animation are not yet applied."
    }
    args.output.with_suffix(".json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
