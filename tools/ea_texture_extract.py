#!/usr/bin/env python3
"""Extract EA SHPS type-2 indexed textures to PNG without modifying inputs."""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import zlib
from pathlib import Path
from typing import Any

if __package__:
    from .shps_extract import (
        ShpsFormatError,
        decode_refpack,
        parse_ea_old_shape_entry,
        parse_shps_entries,
    )
else:  # direct execution as: python tools/ea_texture_extract.py
    from shps_extract import (
        ShpsFormatError,
        decode_refpack,
        parse_ea_old_shape_entry,
        parse_shps_entries,
    )

SHPS_MAGIC = b"SHPS"
PALETTE_TYPES_RGBA8888 = {33, 59}


def unswizzle_ps2_palette_rgba8888(data: bytes) -> bytes:
    """Convert the PS2 256-entry CSM1 palette ordering to linear CSM2 order."""
    if len(data) % 4:
        raise ShpsFormatError("RGBA8888 palette size is not divisible by four")
    colors = len(data) // 4
    if colors % 32:
        raise ShpsFormatError("PS2 RGBA8888 palette color count must be a multiple of 32")
    output = bytearray(len(data))
    for dest_index in range(colors):
        source_index = (
            (dest_index & ~0x18)
            | ((dest_index & 0x08) << 1)
            | ((dest_index & 0x10) >> 1)
        )
        output[dest_index * 4:dest_index * 4 + 4] = data[
            source_index * 4:source_index * 4 + 4
        ]
    return bytes(output)


def scale_ps2_alpha_rgba8888(data: bytes) -> bytes:
    """Expand PS2 GS alpha (0..128, with 128 opaque) to PNG alpha (0..255)."""
    if len(data) % 4:
        raise ShpsFormatError("RGBA8888 palette size is not divisible by four")
    output = bytearray(data)
    for offset in range(3, len(output), 4):
        output[offset] = min(255, (output[offset] * 255) // 128)
    return bytes(output)


def unswizzle_ps2_8bpp(data: bytes, width: int, height: int) -> bytes:
    """Unswizzle standard PS2 8-bit indexed pixels using the GS block layout."""
    if len(data) != width * height:
        raise ShpsFormatError("8bpp image byte count does not match dimensions")
    output = bytearray(len(data))
    for y in range(height):
        for x in range(width):
            block_location = (y & ~0x0F) * width + (x & ~0x0F) * 2
            swap_selector = (((y + 2) >> 2) & 1) * 4
            pos_y = (((y & ~0x03) >> 1) + (y & 1)) & 0x07
            column_location = pos_y * width * 2 + ((x + swap_selector) & 0x07) * 4
            byte_num = ((y >> 1) & 1) + ((x >> 2) & 2)
            source_index = block_location + column_location + byte_num
            if source_index >= len(data):
                raise ShpsFormatError(
                    "PS2 8bpp swizzle mapping exceeds image data; padded dimensions may be required"
                )
            output[y * width + x] = data[source_index]
    return bytes(output)


def _png_chunk(kind: bytes, payload: bytes) -> bytes:
    return (
        struct.pack(">I", len(payload))
        + kind
        + payload
        + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)
    )


def encode_rgba_png(width: int, height: int, rgba: bytes) -> bytes:
    if width <= 0 or height <= 0 or len(rgba) != width * height * 4:
        raise ShpsFormatError("RGBA pixel buffer does not match PNG dimensions")
    scanlines = b"".join(
        b"\x00" + rgba[y * width * 4:(y + 1) * width * 4]
        for y in range(height)
    )
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", zlib.compress(scanlines, level=9))
        + _png_chunk(b"IEND", b"")
    )


def _read_attached_rgba_palette(block: bytes, image_chunk_size: int) -> tuple[bytes, dict[str, Any]]:
    cursor = image_chunk_size
    while cursor + 16 <= len(block):
        attachment = parse_ea_old_shape_entry(block[cursor:])
        if attachment is None:
            break
        size = attachment["declared_block_size"]
        if size < 16 or cursor + size > len(block):
            break
        entry_type = attachment["entry_type"] & 0x7F
        if entry_type in PALETTE_TYPES_RGBA8888:
            palette = block[cursor + 16:cursor + size]
            if len(palette) % 4:
                raise ShpsFormatError("RGBA8888 palette data has a partial color")
            flags = int.from_bytes(block[cursor + 12:cursor + 14], "little")
            was_swizzled = bool(flags & 0x2000)
            if was_swizzled:
                palette = unswizzle_ps2_palette_rgba8888(palette)
            palette = scale_ps2_alpha_rgba8888(palette)
            return palette, {
                "entry_type": entry_type,
                "entry_type_hex": f"0x{entry_type:02X}",
                "width": attachment["width"],
                "height": attachment["height"],
                "size": len(palette),
                "swizzled": was_swizzled,
                "alpha_conversion": "PS2 0..128 to PNG 0..255",
                "sha256": hashlib.sha256(palette).hexdigest(),
            }
        cursor += size
    raise ShpsFormatError("No supported RGBA8888 palette attachment found")


def extract_type2_textures(input_path: Path, output_dir: Path) -> dict[str, Any]:
    if not input_path.is_file():
        raise FileNotFoundError(input_path)
    raw = input_path.read_bytes()
    if raw.startswith(b"\x10\xfb"):
        decoded, _, _ = decode_refpack(raw)
    elif raw.startswith(SHPS_MAGIC):
        decoded = raw
    else:
        raise ShpsFormatError("Input is neither a RefPack stream nor a decoded SHPS container")

    entries = parse_shps_entries(decoded)
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = output_dir / "ea_texture_manifest.json"
    if manifest_path.exists():
        raise FileExistsError(f"Refusing to overwrite {manifest_path}")

    results: list[dict[str, Any]] = []
    for entry in entries:
        block = decoded[entry["offset"]:entry["end"]]
        header = parse_ea_old_shape_entry(block)
        if header is None:
            continue
        raw_type = block[0]
        entry_type = raw_type & 0x7F
        if entry_type != 2 or raw_type & 0x80:
            continue

        width, height = header["width"], header["height"]
        image_data = block[16:header["declared_block_size"]]
        row_stride = (width + 3) & ~3
        pixel_storage_size = row_stride * height
        expected_stored_size = (pixel_storage_size + 15) & ~15
        if len(image_data) != expected_stored_size:
            continue

        palette, palette_info = _read_attached_rgba_palette(
            block, header["declared_block_size"]
        )
        if len(palette) < 256 * 4:
            raise ShpsFormatError(
                f"{entry['name']} palette has {len(palette) // 4} colors; type 2 needs 256"
            )

        image_flags = int.from_bytes(block[12:14], "little")
        image_swizzled = bool(image_flags & 0x2000)
        if image_swizzled:
            if row_stride != width:
                raise ShpsFormatError(
                    "Swizzled type-2 images with padded row stride are not yet supported"
                )
            image_pixels = unswizzle_ps2_8bpp(
                image_data[:pixel_storage_size], width, height
            )
        else:
            image_pixels = b"".join(
                image_data[y * row_stride:y * row_stride + width]
                for y in range(height)
            )

        rgba = bytearray(width * height * 4)
        for index, palette_index in enumerate(image_pixels):
            src = palette_index * 4
            rgba[index * 4:index * 4 + 4] = palette[src:src + 4]

        name = f"{entry['name']}_{entry['index']:02d}.png"
        image_path = output_dir / name
        if image_path.exists():
            raise FileExistsError(f"Refusing to overwrite {image_path}")
        png_data = encode_rgba_png(width, height, bytes(rgba))
        image_path.write_bytes(png_data)
        results.append({
            "directory_name": entry["name"],
            "directory_index": entry["index"],
            "entry_type": entry_type,
            "width": width,
            "height": height,
            "image_data_size": len(image_data),
            "row_stride": row_stride,
            "pixel_storage_size": pixel_storage_size,
            "trailing_alignment_size": len(image_data) - pixel_storage_size,
            "image_swizzled": image_swizzled,
            "palette": palette_info,
            "png": name,
            "png_size": len(png_data),
            "png_sha256": hashlib.sha256(png_data).hexdigest(),
        })

    manifest = {
        "schema": 1,
        "source": str(input_path),
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "decoded_shps_sha256": hashlib.sha256(decoded).hexdigest(),
        "textures_extracted": len(results),
        "textures": results,
        "note": "Only EA type-2 8bpp indexed images with supported RGBA8888 palette attachments are exported.",
    }
    with manifest_path.open("x", encoding="utf-8") as stream:
        json.dump(manifest, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
    return manifest


def extract_texture_tree(input_root: Path, output_root: Path) -> dict[str, Any]:
    """Batch-export supported textures while preserving each source's relative path."""
    if not input_root.is_dir():
        raise NotADirectoryError(input_root)
    summary_path = output_root / "ea_texture_batch_manifest.json"
    if summary_path.exists():
        raise FileExistsError(f"Refusing to overwrite {summary_path}")
    sources = sorted(
        set(input_root.rglob("*.ssh"))
        | set(input_root.rglob("*.SSH"))
        | set(input_root.rglob("*.shps"))
        | set(input_root.rglob("*.SHPS"))
        | set(input_root.rglob("*.decoded"))
    )
    summary: dict[str, Any] = {
        "schema": 1,
        "input_root": str(input_root),
        "output_root": str(output_root),
        "files_seen": len(sources),
        "files_with_textures": 0,
        "textures_extracted": 0,
        "errors": [],
        "results": [],
    }
    for source in sources:
        relative = source.relative_to(input_root)
        destination = output_root / relative.parent / source.stem
        try:
            result = extract_type2_textures(source, destination)
            count = result["textures_extracted"]
            summary["textures_extracted"] += count
            if count:
                summary["files_with_textures"] += 1
            summary["results"].append({
                "source": relative.as_posix(),
                "output": destination.relative_to(output_root).as_posix(),
                "textures_extracted": count,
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
    parser.add_argument("input", type=Path, help="RefPack .ssh file, decoded .shps container, or directory tree")
    parser.add_argument("output", type=Path, help="New output directory; existing files are not overwritten")
    args = parser.parse_args()
    if args.input.is_dir():
        result = extract_texture_tree(args.input, args.output)
        print(json.dumps({
            "files_seen": result["files_seen"],
            "files_with_textures": result["files_with_textures"],
            "textures_extracted": result["textures_extracted"],
            "errors": len(result["errors"]),
            "output": str(args.output),
        }, indent=2))
        return 1 if result["errors"] else 0
    result = extract_type2_textures(args.input, args.output)
    print(json.dumps({
        "textures_extracted": result["textures_extracted"],
        "output": str(args.output),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
