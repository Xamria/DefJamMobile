#!/usr/bin/env python3
"""Assemble a textured original Def Jam fighter from independently decoded EAGL parts."""
from __future__ import annotations

import argparse
import json
import math
import struct
from pathlib import Path

from ea_eagl_assemble import read_glb
from ea_eagl_mesh import compute_normals


def align4(buffer: bytearray):
    buffer.extend(b"\0" * ((4 - len(buffer) % 4) % 4))


def write_textured_glb(output: Path, parts: list[tuple[Path, Path | None]]):
    binary = bytearray()
    views, accessors, images, textures, materials, primitives = [], [], [], [], [], []

    def float_accessor(rows, width: int, kind: str, bounds: bool = False):
        align4(binary)
        offset = len(binary)
        flat = [float(v) for row in rows for v in row]
        if not all(math.isfinite(v) for v in flat):
            raise ValueError("Non-finite vertex attribute encountered")
        binary.extend(struct.pack("<" + "f" * len(flat), *flat))
        view = len(views)
        views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(flat) * 4})
        accessor = {"bufferView": view, "componentType": 5126, "count": len(rows), "type": kind}
        if bounds:
            accessor["min"] = [min(row[i] for row in rows) for i in range(width)]
            accessor["max"] = [max(row[i] for row in rows) for i in range(width)]
        index = len(accessors)
        accessors.append(accessor)
        return index

    for part_path, texture_path in parts:
        mesh = read_glb(part_path)
        if not mesh.positions or not mesh.indices:
            raise ValueError(f"Empty mesh component: {part_path}")
        if any(i < 0 or i >= len(mesh.positions) for i in mesh.indices):
            raise ValueError(f"Invalid triangle index in {part_path}")
        normals = compute_normals(mesh)
        uvs = mesh.uvs if len(mesh.uvs) == len(mesh.positions) else [(0.0, 0.0)] * len(mesh.positions)
        pos_accessor = float_accessor(mesh.positions, 3, "VEC3", True)
        norm_accessor = float_accessor(normals, 3, "VEC3")
        uv_accessor = float_accessor(uvs, 2, "VEC2")
        align4(binary)
        index_offset = len(binary)
        binary.extend(struct.pack("<" + "I" * len(mesh.indices), *mesh.indices))
        index_view = len(views)
        views.append({"buffer": 0, "byteOffset": index_offset, "byteLength": len(mesh.indices) * 4})
        index_accessor = len(accessors)
        accessors.append({"bufferView": index_view, "componentType": 5125, "count": len(mesh.indices), "type": "SCALAR"})

        if texture_path is not None:
            if not texture_path.is_file():
                raise FileNotFoundError(texture_path)
            texture_bytes = texture_path.read_bytes()
            if not texture_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
                raise ValueError(f"Expected PNG texture: {texture_path}")
            align4(binary)
            image_offset = len(binary)
            binary.extend(texture_bytes)
            image_view = len(views)
            views.append({"buffer": 0, "byteOffset": image_offset, "byteLength": len(texture_bytes)})
            image_index = len(images)
            images.append({"bufferView": image_view, "mimeType": "image/png", "name": texture_path.stem})
            texture_index = len(textures)
            textures.append({"sampler": 0, "source": image_index})
            material = {
                "name": part_path.stem,
                "doubleSided": True,
                "pbrMetallicRoughness": {
                    "baseColorTexture": {"index": texture_index},
                    "metallicFactor": 0.0,
                    "roughnessFactor": 0.82
                }
            }
        else:
            material = {
                "name": part_path.stem,
                "doubleSided": True,
                "pbrMetallicRoughness": {
                    "baseColorFactor": [0.24, 0.24, 0.27, 1.0],
                    "metallicFactor": 0.0,
                    "roughnessFactor": 0.88
                }
            }
        material_index = len(materials)
        materials.append(material)
        primitives.append({
            "attributes": {
                "POSITION": pos_accessor,
                "NORMAL": norm_accessor,
                "TEXCOORD_0": uv_accessor
            },
            "indices": index_accessor,
            "material": material_index,
            "mode": 4
        })

    document = {
        "asset": {"version": "2.0", "generator": "DefJamMobile independent EAGL PS2 importer"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": "DefJam_DefaultMale_Textured", "mesh": 0}],
        "meshes": [{"name": "DefJam_DefaultMale_Textured", "primitives": primitives}],
        "materials": materials,
        "buffers": [{"byteLength": len(binary)}],
        "bufferViews": views,
        "accessors": accessors
    }
    if images:
        document["images"] = images
        document["textures"] = textures
        document["samplers"] = [{
            "magFilter": 9729,
            "minFilter": 9987,
            "wrapS": 10497,
            "wrapT": 10497
        }]
    json_chunk = json.dumps(document, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    json_chunk += b" " * ((4 - len(json_chunk) % 4) % 4)
    align4(binary)
    total = 12 + 8 + len(json_chunk) + 8 + len(binary)
    glb = bytearray(struct.pack("<4sII", b"glTF", 2, total))
    glb.extend(struct.pack("<I4s", len(json_chunk), b"JSON"))
    glb.extend(json_chunk)
    glb.extend(struct.pack("<I4s", len(binary), b"BIN\0"))
    glb.extend(binary)
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite {output}")
    output.write_bytes(glb)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--part", action="append", required=True, type=Path)
    parser.add_argument("--texture", action="append", required=True,
                        help="PNG texture for corresponding --part; use '-' for no texture")
    args = parser.parse_args()
    if len(args.part) != len(args.texture):
        parser.error("Each --part must have exactly one corresponding --texture")
    parts = [(p, None if t == "-" else Path(t)) for p, t in zip(args.part, args.texture)]
    records = []
    for path, texture in parts:
        mesh = read_glb(path)
        records.append({
            "mesh": path.name,
            "texture": texture.name if texture else None,
            "vertices": len(mesh.positions),
            "triangles": len(mesh.indices) // 3
        })
    write_textured_glb(args.output, parts)
    all_meshes = [read_glb(p) for p, _ in parts]
    positions = [v for mesh in all_meshes for v in mesh.positions]
    mins = [min(v[i] for v in positions) for i in range(3)]
    maxs = [max(v[i] for v in positions) for i in range(3)]
    summary = {
        "schema": 1,
        "model": "DefJam_DefaultMale_Textured",
        "components": records,
        "vertices": sum(r["vertices"] for r in records),
        "triangles": sum(r["triangles"] for r in records),
        "bounds_min": mins,
        "bounds_max": maxs,
        "status": "static bind-pose mesh; original UVs and decoded PNG textures embedded; skeletal animation not yet applied"
    }
    args.output.with_suffix(".json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
