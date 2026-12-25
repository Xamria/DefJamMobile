#!/usr/bin/env python3
"""Decode a Def Jam PS2 EAGL model object into a static glTF 2.0 binary.

This is an independent implementation of the PS2 EAGL path used by the game:
ELF relocations -> __Model geometry list -> render programs -> PS2 DMA source
chains -> VIF UNPACK batches -> slot-ordered triangle strips.

The exporter emits a static mesh with source VIF normals and preserves the
per-vertex VU matrix-offset field as a custom glTF attribute. It does not yet
resolve that field to a confirmed skeleton hierarchy or decode animation playback.
"""
from __future__ import annotations

import argparse
import json
import math
import struct
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

try:
    from .resource_import import read_archive_index
    from .shps_extract import decode_refpack, ShpsFormatError
    from .ea_model_probe import probe_elf_object
except ImportError:  # direct execution: python tools/ea_eagl_mesh.py
    from resource_import import read_archive_index
    from shps_extract import decode_refpack, ShpsFormatError
    from ea_model_probe import probe_elf_object


class EaglFormatError(ValueError):
    pass


def u16(data: bytes, at: int) -> int:
    if at < 0 or at + 2 > len(data):
        raise EaglFormatError(f"u16 outside buffer at 0x{at:x}")
    return struct.unpack_from("<H", data, at)[0]


def s16(data: bytes, at: int) -> int:
    if at < 0 or at + 2 > len(data):
        raise EaglFormatError(f"s16 outside buffer at 0x{at:x}")
    return struct.unpack_from("<h", data, at)[0]


def u32(data: bytes, at: int) -> int:
    if at < 0 or at + 4 > len(data):
        raise EaglFormatError(f"u32 outside buffer at 0x{at:x}")
    return struct.unpack_from("<I", data, at)[0]


def f32(data: bytes, at: int) -> float:
    if at < 0 or at + 4 > len(data):
        raise EaglFormatError(f"f32 outside buffer at 0x{at:x}")
    return struct.unpack_from("<f", data, at)[0]


def cstring(data: bytes, at: int, limit: int = 65536) -> str:
    if at < 0 or at >= len(data):
        return ""
    end = data.find(b"\0", at, min(len(data), at + limit))
    if end < 0:
        return ""
    return data[at:end].decode("ascii", errors="replace")


@dataclass
class Section:
    index: int
    name_offset: int
    kind: int
    offset: int
    size: int
    link: int
    info: int
    entry_size: int


@dataclass
class Symbol:
    name: str
    value: int
    size: int
    info: int
    section_index: int


@dataclass
class Relocation:
    target: Optional[int] = None
    external: Optional[str] = None


class EaglObject:
    def __init__(self, elf: bytes):
        if len(elf) < 52 or elf[:4] != b"\x7fELF":
            raise EaglFormatError("Input is not an ELF object")
        if elf[4:7] != b"\x01\x01\x01":
            raise EaglFormatError("Only ELF32 little-endian objects are supported")
        if u16(elf, 16) != 1 or u16(elf, 18) != 8:
            raise EaglFormatError("Expected MIPS ET_REL")
        shoff = u32(elf, 32)
        shentsize, shnum, shstrndx = u16(elf, 46), u16(elf, 48), u16(elf, 50)
        if shentsize < 40 or shnum == 0 or shstrndx >= shnum:
            raise EaglFormatError("Invalid ELF section table")
        if shoff + shentsize * shnum > len(elf):
            raise EaglFormatError("ELF section table is out of bounds")
        self.sections: list[Section] = []
        raw = []
        for i in range(shnum):
            at = shoff + i * shentsize
            row = struct.unpack_from("<10I", elf, at)
            name, kind, _flags, _addr, offset, size, link, info, _align, entsize = row
            if kind != 8 and size and (offset > len(elf) or offset + size > len(elf)):
                raise EaglFormatError(f"ELF section {i} is out of bounds")
            raw.append(row)
            self.sections.append(Section(i, name, kind, offset, size, link, info, entsize))
        shstr = self.sections[shstrndx]
        names = elf[shstr.offset:shstr.offset + shstr.size]
        for section in self.sections:
            section.name = cstring(names, section.name_offset) if hasattr(section, "name_offset") else ""
        # Store names separately because Section is intentionally a compact ELF record.
        self.section_names = [cstring(names, row[0]) if row[0] else "" for row in raw]
        self.section_by_name = {name: self.sections[i] for i, name in enumerate(self.section_names)}
        data_section = self.section_by_name.get(".data")
        if data_section is None:
            raise EaglFormatError("ELF object has no .data section")
        self.data_index = data_section.index
        self.data = elf[data_section.offset:data_section.offset + data_section.size]
        self.symbol_tables: dict[int, list[Symbol]] = {}
        self.symbols: list[Symbol] = []
        for section in self.sections:
            if section.kind != 2:
                continue
            entsize = section.entry_size or 16
            if entsize < 16 or section.size % entsize:
                raise EaglFormatError("Malformed ELF symbol table")
            if section.link >= len(self.sections) or self.sections[section.link].kind != 3:
                raise EaglFormatError("Invalid ELF symbol string-table link")
            strings_section = self.sections[section.link]
            strings = elf[strings_section.offset:strings_section.offset + strings_section.size]
            table = []
            for pos in range(section.offset, section.offset + section.size, entsize):
                nameoff, value, size = struct.unpack_from("<III", elf, pos)
                info, _other, shndx = struct.unpack_from("<BBH", elf, pos + 12)
                name = cstring(strings, nameoff) if nameoff else ""
                sym = Symbol(name, value, size, info, shndx)
                table.append(sym)
                if name and shndx == self.data_index:
                    self.symbols.append(sym)
            self.symbol_tables[section.index] = table
        self.relocations: dict[int, Relocation] = {}
        for section in self.sections:
            if section.kind != 9 or section.info != self.data_index:
                continue
            entsize = section.entry_size or 8
            if entsize < 8 or section.size % entsize:
                raise EaglFormatError("Malformed ELF REL section")
            symbols = self.symbol_tables.get(section.link)
            if symbols is None:
                raise EaglFormatError("REL section has no linked symbol table")
            for pos in range(section.offset, section.offset + section.size, entsize):
                target_offset, info = struct.unpack_from("<II", elf, pos)
                sym_index, reloc_type = info >> 8, info & 0xff
                if reloc_type != 2 or target_offset + 4 > len(self.data):
                    continue
                if sym_index >= len(symbols):
                    raise EaglFormatError("Relocation symbol index is out of bounds")
                sym = symbols[sym_index]
                addend = u32(self.data, target_offset)
                if sym.section_index == self.data_index:
                    self.relocations[target_offset] = Relocation(target=addend + sym.value)
                else:
                    self.relocations[target_offset] = Relocation(external=sym.name)

    def ptr(self, at: int) -> Optional[int]:
        reloc = self.relocations.get(at)
        return reloc.target if reloc and reloc.external is None else None

    def external(self, at: int) -> Optional[str]:
        reloc = self.relocations.get(at)
        return reloc.external if reloc else None

    def word(self, at: int) -> int:
        return u32(self.data, at) if 0 <= at <= len(self.data) - 4 else 0


@dataclass
class Batch:
    pos16: Optional[bytes] = None
    pos3x16: Optional[bytes] = None
    posf: Optional[bytes] = None
    uv16: Optional[bytes] = None
    uvf: Optional[bytes] = None
    normal: Optional[bytes] = None
    vertex_aux: Optional[bytes] = None
    color: Optional[bytes] = None
    count: int = 0
    restarts: list[int] = field(default_factory=list)
    header_seen: bool = False


@dataclass
class Mesh:
    positions: list[tuple[float, float, float]] = field(default_factory=list)
    uvs: list[tuple[float, float]] = field(default_factory=list)
    normals: list[tuple[float, float, float]] = field(default_factory=list)
    vu_matrix_offsets: list[int] = field(default_factory=list)
    candidate_blend_weights: list[tuple[float, float, float, float]] = field(default_factory=list)
    colors: list[tuple[float, float, float, float]] = field(default_factory=list)
    indices: list[int] = field(default_factory=list)
    draws: int = 0
    parts: int = 0
    textures: set[str] = field(default_factory=set)
    warnings: list[str] = field(default_factory=list)


def vif_unpack_size(cmd: int, count: int) -> int:
    vn, vl = (cmd >> 2) & 3, cmd & 3
    bits = 16 if vl == 3 else (32 >> vl) * (vn + 1)
    return ((bits * count + 31) // 32) * 4


def parse_vif(vif: bytes):
    p = 0
    while p + 4 <= len(vif):
        at = p
        word = u32(vif, p)
        p += 4
        cmd, num, imm = (word >> 24) & 0x7f, (word >> 16) & 0xff, word & 0xffff
        count = num or 256
        if cmd >= 0x60:
            size = vif_unpack_size(cmd, count)
        elif cmd == 0x20:
            size = 4
        elif cmd in (0x30, 0x31):
            size = 16
        elif cmd == 0x4a:
            size = count * 8
        elif cmd in (0x50, 0x51):
            size = (imm or 65536) * 16
        else:
            size = 0
        size = min(size, len(vif) - p)
        yield {
            "offset": at, "cmd": cmd, "num": num, "count": count, "imm": imm,
            "format": cmd & 0x0f, "address": imm & 0x3ff,
            "unsigned": bool(imm & 0x4000), "tops": bool(imm & 0x8000),
            "unpack": cmd >= 0x60, "kick": cmd in (0x14, 0x15, 0x17),
            "payload_offset": p, "payload_size": size,
        }
        p += size


def texture_name(symbol: str) -> str:
    marker = "SHAPENAME="
    i = symbol.find(marker)
    if i < 0:
        return symbol
    rest = symbol[i + len(marker):]
    return rest.split(",", 1)[0].split(";", 1)[0]


def flatten_dma(obj: EaglObject, start: int, inline: bool = False, variant: int = 0):
    if inline:
        qwc = obj.word(start) & 0xffff
        source = obj.ptr(start + 4)
        if source is None:
            source = obj.word(start + 4)
        if source < 0 or source + qwc * 16 > len(obj.data):
            raise EaglFormatError("Inline DMA REF is out of bounds")
        return obj.data[source:source + qwc * 16]
    # A run of empty CALL tags at the start is a geometry-variation table.
    table = 0
    while table < 64:
        at = start + table * 16
        tag = obj.word(at)
        if ((tag >> 28) & 7) != 5 or (tag & 0xffff) != 0 or obj.ptr(at + 4) is None:
            break
        table += 1
    if table > 1:
        start = obj.ptr(start + min(variant, table - 1) * 16 + 4)
    output = bytearray()
    stack: list[int] = []
    at = start
    for _ in range(100000):
        tag = obj.word(at)
        qwc, ident = tag & 0xffff, (tag >> 28) & 7
        address = obj.ptr(at + 4)
        if address is None:
            address = obj.word(at + 4)

        def take(source: int, count: int):
            length = count * 16
            # Some source-chain tags are runtime/external references rather than
            # .data payloads. They do not contribute bytes to the static mesh.
            if source < 0 or source + length > len(obj.data):
                return
            output.extend(obj.data[source:source + length])

        if ident in (3, 4):            # REF / REFS
            take(address, qwc)
            at += 16
        elif ident == 1:               # CNT
            take(at + 16, qwc)
            at += 16 + qwc * 16
        elif ident == 2:               # NEXT
            take(at + 16, qwc)
            at = address
        elif ident == 5:               # CALL
            take(at + 16, qwc)
            stack.append(at + 16 + qwc * 16)
            at = address
        elif ident == 6:               # RET
            take(at + 16, qwc)
            if not stack:
                return bytes(output)
            at = stack.pop()
        elif ident == 0:               # REFE
            take(address, qwc)
            return bytes(output)
        else:                          # END
            take(at + 16, qwc)
            return bytes(output)
        if len(output) > 64 * 1024 * 1024:
            raise EaglFormatError("DMA chain exceeds safety limit")
    raise EaglFormatError("DMA chain did not terminate")


def emit_batch(batch: Batch, scale, half, mesh: Mesh, line_list: bool = False, blend_table=None):
    if batch.count < 3 or not any((batch.pos16, batch.pos3x16, batch.posf)):
        return
    n = batch.count
    base = len(mesh.positions)
    slots: dict[int, int] = {}
    for i in range(n):
        if batch.pos16 is not None and i * 8 + 6 <= len(batch.pos16):
            x, y, z = struct.unpack_from("<3H", batch.pos16, i * 8)
            pos = tuple((v / 65536.0) * scale[k] - half[k] for k, v in enumerate((x, y, z)))
        elif batch.pos3x16 is not None and i * 6 + 6 <= len(batch.pos3x16):
            x, y, z = struct.unpack_from("<3H", batch.pos3x16, i * 6)
            pos = tuple((v / 65536.0) * scale[k] - half[k] for k, v in enumerate((x, y, z)))
        elif batch.posf is not None and i * 12 + 12 <= len(batch.posf):
            pos = struct.unpack_from("<3f", batch.posf, i * 12)
        else:
            continue
        mesh.positions.append(tuple(float(v) for v in pos))

        if batch.uv16 is not None and i * 8 + 8 <= len(batch.uv16):
            u, v, slot_a, slot_b = struct.unpack_from("<4h", batch.uv16, i * 8)
            mesh.uvs.append((u / 4096.0, 1.0 - v / 4096.0))
            if slot_a >= 0:
                slots[slot_a // 3] = base + i
            if slot_b >= 0:
                slots[slot_b // 3] = base + i
        elif batch.uvf is not None and i * 8 + 8 <= len(batch.uvf):
            uv = struct.unpack_from("<2f", batch.uvf, i * 8)
            mesh.uvs.append((uv[0], 1.0 - uv[1]))
            slots[i] = base + i
        else:
            mesh.uvs.append((0.0, 0.0))
            slots[i] = base + i

        if batch.color is not None and i * 4 + 4 <= len(batch.color):
            rgba = batch.color[i * 4:i * 4 + 4]
            mesh.colors.append(tuple(v / 128.0 for v in rgba))
        else:
            mesh.colors.append((1.0, 1.0, 1.0, 1.0))

        aux_normal = None
        matrix_offset = 0xffffffff
        if batch.vertex_aux is not None and i * 16 + 16 <= len(batch.vertex_aux):
            nx, ny, nz, matrix_offset = struct.unpack_from("<3fI", batch.vertex_aux, i * 16)
            aux_normal = (nx, ny, nz)
        if batch.normal is not None and i * 12 + 12 <= len(batch.normal):
            normal = struct.unpack_from("<3f", batch.normal, i * 12)
        else:
            normal = aux_normal
        if normal is not None:
            length = math.sqrt(sum(v * v for v in normal))
            mesh.normals.append(tuple(v / length for v in normal) if length > 1e-10 else (0.0, 0.0, 0.0))
        else:
            mesh.normals.append((0.0, 0.0, 0.0))
        mesh.vu_matrix_offsets.append(matrix_offset)
        slot = matrix_offset // 7 if matrix_offset != 0xffffffff and matrix_offset % 7 == 0 else -1
        weights = blend_table[slot] if blend_table is not None and 0 <= slot < len(blend_table) else (0.0, 0.0, 0.0, 0.0)
        mesh.candidate_blend_weights.append(weights)

    if line_list or not slots:
        return
    restarts = set()
    for value in batch.restarts:
        if value == 0:
            break
        restarts.add(value // 3)
    max_slot = max(slots)
    strip_start = 0
    before = len(mesh.indices)
    for k in range(2, max_slot + 1):
        if k - 2 in restarts or k - 2 == 0:
            strip_start = k - 2
        if k in restarts or k - 1 in restarts:
            continue
        a, b, c = slots.get(k - 2), slots.get(k - 1), slots.get(k)
        if a is None or b is None or c is None or a == b or b == c or a == c:
            continue
        if ((k - strip_start) & 1) == 0:
            mesh.indices.extend((a, b, c))
        else:
            mesh.indices.extend((b, a, c))


def validated_dma_stream(obj: EaglObject, chain: int, inline: bool) -> bytes:
    """Return a DMA stream only when strict provenance agrees with legacy flattening.

    Program scans can encounter data words that resemble DMA entry points. A
    candidate is not safe to decode merely because the permissive flattener
    returns bytes: the complete chain must terminate in-bounds and its source
    reconstruction must match the legacy stream exactly.
    """
    try:
        from .ea_dma_provenance import trace_dma
    except ImportError:
        from ea_dma_provenance import trace_dma
    strict_stream, _spans = trace_dma(obj, chain, inline)
    legacy_stream = flatten_dma(obj, chain, inline)
    if strict_stream != legacy_stream:
        raise EaglFormatError(
            f"Strict DMA provenance differs from legacy flattening at {chain:#x}"
        )
    return strict_stream


def decode_draw(obj: EaglObject, chain: int, inline: bool, scale, half, mesh: Mesh,
                vif: bytes | None = None):
    if vif is None:
        vif = flatten_dma(obj, chain, inline)
    current = Batch()
    blend_table = None
    for command in parse_vif(vif):
        if command["kick"]:
            emit_batch(current, scale, half, mesh, blend_table=blend_table)
            current = Batch()
            continue
        if not command["unpack"]:
            continue
        if not command["tops"]:
            if command["format"] == 0x0c and command["address"] == 4:
                start = command["payload_offset"]
                count = command["count"]
                if command["payload_size"] >= count * 16:
                    blend_table = list(struct.iter_unpack("<4f", vif[start:start+count*16]))
            continue
        size = command["payload_size"]
        expected = vif_unpack_size(command["cmd"], command["count"])
        if size < expected:
            continue
        payload = vif[command["payload_offset"]:command["payload_offset"] + size]
        n, fmt = command["count"], command["format"]
        if n == 1:
            if fmt == 0x0c and command["address"] == 0:
                current.header_seen = True
            elif fmt == 0x0e and current.header_seen:
                current.restarts.extend(payload[:4])
            continue
        if fmt == 0x0d and command["unsigned"] and current.pos16 is None and current.posf is None:
            current.pos16, current.count = payload, n
        elif fmt == 0x0d and not command["unsigned"] and current.uv16 is None:
            current.uv16 = payload
        elif fmt == 0x09 and command["unsigned"] and current.pos3x16 is None:
            current.pos3x16, current.count = payload, n
        elif fmt == 0x08 and current.pos16 is None and current.pos3x16 is None and current.posf is None:
            current.posf, current.count = payload, n
        elif fmt == 0x08 and current.normal is None:
            current.normal = payload
        elif fmt == 0x0c and command["address"] == 0x07c and current.vertex_aux is None:
            current.vertex_aux = payload
        elif fmt == 0x04 and current.uvf is None:
            current.uvf = payload
        elif fmt == 0x0e and current.color is None:
            current.color = payload
    emit_batch(current, scale, half, mesh, blend_table=blend_table)


def decode_program(obj: EaglObject, start: int, scale, half, mesh: Mesh, known_programs: set[int]):
    at = start
    for _ in range(20000):
        if at + 8 > len(obj.data):
            break
        word = obj.word(at)
        if word == 0 and obj.word(at + 4) == 0 and at > start:
            break
        if (word >> 24) == 1 and at > start and (obj.external(at + 4) or "").endswith("__EAGLMicroCode") and at in known_programs:
            break
        if word == 0x04000002 and obj.ptr(at + 4) is not None:
            chain = obj.ptr(at + 4)
            try:
                vif = validated_dma_stream(obj, chain, False)
            except (ValueError, EaglFormatError) as exc:
                mesh.warnings.append(
                    f"Skipped unverified DMA candidate at {chain:#x}: {exc}"
                )
            else:
                decode_draw(obj, chain, False, scale, half, mesh, vif=vif)
                mesh.draws += 1
            at += 8
            continue
        if word == 0x14000004 and ((obj.word(at + 4) >> 28) & 7) in (3, 4):
            chain = at + 4
            try:
                vif = validated_dma_stream(obj, chain, True)
            except (ValueError, EaglFormatError) as exc:
                mesh.warnings.append(
                    f"Skipped unverified inline DMA candidate at {chain:#x}: {exc}"
                )
            else:
                decode_draw(obj, chain, True, scale, half, mesh, vif=vif)
                mesh.draws += 1
            at += 20
            continue
        at += 4


def decode_model(obj: EaglObject, model_symbol: Symbol) -> tuple[Mesh, dict]:
    m = model_symbol.value
    scale = tuple(f32(obj.data, m + 0x4c + i * 4) for i in range(3))
    half = tuple(f32(obj.data, m + 0x5c + i * 4) for i in range(3))
    geometry = obj.ptr(m + 0xcc)
    mesh = Mesh()
    for relocation in obj.relocations.values():
        if relocation.external and "SHAPENAME=" in relocation.external:
            mesh.textures.add(texture_name(relocation.external))
    if geometry is None or not (0 <= geometry < len(obj.data)):
        return mesh, {"geometry_pointer": geometry, "parts_found": 0}
    programs: set[int] = set()
    parts = 0
    ordered_programs: list[int] = []
    for part_index in range(1, 512):
        entry = obj.ptr(geometry + part_index * 4)
        if entry is None:
            break
        array = obj.ptr(entry)
        if array is None:
            continue
        part_programs = []
        for i in range(64):
            program = obj.ptr(array + i * 4)
            if program is None:
                break
            if (obj.word(program) >> 24) != 1:
                break
            if not (obj.external(program + 4) or "").endswith("__EAGLMicroCode"):
                break
            if program not in programs:
                programs.add(program)
                ordered_programs.append(program)
                part_programs.append(program)
        if part_programs:
            parts += 1
    for program in ordered_programs:
        decode_program(obj, program, scale, half, mesh, programs)
    mesh.parts = parts
    return mesh, {
        "geometry_pointer": geometry,
        "parts_found": parts,
        "programs_found": len(programs),
        "quant_scale": scale,
        "quant_half": half,
    }


def compute_normals(mesh: Mesh):
    if (len(mesh.normals) == len(mesh.positions)
            and all(sum(v * v for v in n) > 1e-8 for n in mesh.normals)):
        return mesh.normals
    accum = [[0.0, 0.0, 0.0] for _ in mesh.positions]
    for i in range(0, len(mesh.indices), 3):
        a, b, c = (mesh.positions[mesh.indices[i + k]] for k in range(3))
        ab = tuple(b[k] - a[k] for k in range(3))
        ac = tuple(c[k] - a[k] for k in range(3))
        n = (ab[1] * ac[2] - ab[2] * ac[1], ab[2] * ac[0] - ab[0] * ac[2], ab[0] * ac[1] - ab[1] * ac[0])
        for index in mesh.indices[i:i + 3]:
            for k in range(3):
                accum[index][k] += n[k]
    result = []
    for n in accum:
        length = math.sqrt(sum(v * v for v in n))
        result.append(tuple(v / length for v in n) if length > 1e-10 else (0.0, 1.0, 0.0))
    return result


def write_glb(path: Path, mesh: Mesh, name: str, candidate_skeleton: dict | None = None):
    if not mesh.positions or not mesh.indices:
        raise EaglFormatError("Decoded EAGL model contains no drawable triangles")
    normals = compute_normals(mesh)
    uvs = mesh.uvs if len(mesh.uvs) == len(mesh.positions) else [(0.0, 0.0)] * len(mesh.positions)
    binary = bytearray()
    views, accessors = [], []

    def append_floats(rows, width, kind, include_bounds=False):
        while len(binary) % 4:
            binary.append(0)
        offset = len(binary)
        flat = []
        for row in rows:
            if isinstance(row, (list, tuple)) and row and isinstance(row[0], (list, tuple)):
                flat.extend(float(value) for matrix_row in row for value in matrix_row)
            else:
                flat.extend(float(value) for value in row)
        binary.extend(struct.pack("<" + "f" * len(flat), *flat))
        view = len(views)
        views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(flat) * 4})
        accessor = {"bufferView": view, "componentType": 5126, "count": len(rows), "type": kind}
        if include_bounds:
            accessor["min"] = [min(row[i] for row in rows) for i in range(width)]
            accessor["max"] = [max(row[i] for row in rows) for i in range(width)]
        index = len(accessors)
        accessors.append(accessor)
        return index

    def append_uints(values):
        while len(binary) % 4:
            binary.append(0)
        offset = len(binary)
        binary.extend(struct.pack("<" + "I" * len(values), *values))
        view = len(views)
        views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(values) * 4})
        index = len(accessors)
        accessors.append({"bufferView": view, "componentType": 5125, "count": len(values), "type": "SCALAR"})
        return index

    def append_uint16(rows, width):
        while len(binary) % 4:
            binary.append(0)
        offset = len(binary)
        flat = [int(value) for row in rows for value in row]
        binary.extend(struct.pack("<" + "H" * len(flat), *flat))
        view = len(views)
        views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(flat) * 2})
        index = len(accessors)
        accessors.append({"bufferView": view, "componentType": 5123, "count": len(rows), "type": "VEC4"})
        return index

    position_accessor = append_floats(mesh.positions, 3, "VEC3", True)
    normal_accessor = append_floats(normals, 3, "VEC3")
    uv_accessor = append_floats(uvs, 2, "VEC2")
    blend_accessor = None
    if len(mesh.candidate_blend_weights) == len(mesh.positions) and any(any(w) for w in mesh.candidate_blend_weights):
        blend_accessor = append_floats(mesh.candidate_blend_weights, 4, "VEC4")
    matrix_offset_accessor = None
    matrix_slot_accessor = None
    valid_matrix_offsets = (
        len(mesh.vu_matrix_offsets) == len(mesh.positions)
        and any(v != 0xffffffff for v in mesh.vu_matrix_offsets)
    )
    if valid_matrix_offsets:
        matrix_offset_accessor = append_uints(mesh.vu_matrix_offsets)
        # Observed EAGL vertex records address 7-qword VU matrix-palette entries.
        # Keep the raw VU offset as authoritative; expose a slot only when every
        # populated offset is aligned to the observed 7-qword record stride.
        populated_offsets = [v for v in mesh.vu_matrix_offsets if v != 0xffffffff]
        if all(v % 7 == 0 for v in populated_offsets):
            matrix_slots = [0xffffffff if v == 0xffffffff else v // 7 for v in mesh.vu_matrix_offsets]
            matrix_slot_accessor = append_uints(matrix_slots)
    while len(binary) % 4:
        binary.append(0)
    index_offset = len(binary)
    binary.extend(struct.pack("<" + "I" * len(mesh.indices), *mesh.indices))
    index_view = len(views)
    views.append({"buffer": 0, "byteOffset": index_offset, "byteLength": len(mesh.indices) * 4})
    index_accessor = len(accessors)
    accessors.append({"bufferView": index_view, "componentType": 5125, "count": len(mesh.indices), "type": "SCALAR"})

    joints_accessor = None
    weights_accessor = None
    inverse_bind_accessor = None
    skin = None
    bone_nodes = []
    skin_nodes = []
    if candidate_skeleton is not None:
        names = candidate_skeleton["names"]
        parents = candidate_skeleton["parents"]
        locals_ = candidate_skeleton["local_matrices"]
        inverse_bind = candidate_skeleton["inverse_bind_matrices"]
        bone_count = len(names)
        if bone_count != len(parents) or bone_count != len(locals_) or bone_count != len(inverse_bind):
            raise EaglFormatError("Candidate skeleton dimensions do not match")
        bone_nodes = []
        for bone_index in range(bone_count):
            node = {"name": names[bone_index]}
            matrix = locals_[bone_index]
            if isinstance(matrix, list) and len(matrix) == 4 and all(len(row) == 4 for row in matrix):
                node["matrix"] = [
                    matrix[column][row]
                    for column in range(4)
                    for row in range(4)
                ]
            bone_nodes.append(node)
        skin_nodes = list(range(1, bone_count + 1))
        for bone_index in range(bone_count):
            parent = parents[bone_index]
            if parent is not None:
                bone_nodes[parent].setdefault("children", [])
                bone_nodes[parent]["children"].append(bone_index + 1)
        root_children = [bone_index + 1 for bone_index, parent in enumerate(parents) if parent is None]
        root = {"name": name, "mesh": 0}
        if root_children:
            root["children"] = root_children
        nodes = [root] + bone_nodes
        influences = candidate_skeleton.get("vertex_influences")
        if influences is not None:
            if len(influences) != len(mesh.positions):
                raise EaglFormatError("Vertex influence count does not match positions")
            joint_rows = []
            weight_rows = []
            for joint_values, weight_values in influences:
                if (
                    len(joint_values) != 4 or len(weight_values) != 4
                    or any(not isinstance(value, int) or not 0 <= value < bone_count
                           for value in joint_values)
                    or any(not math.isfinite(float(value)) or float(value) < 0
                           for value in weight_values)
                    or abs(sum(float(value) for value in weight_values) - 1.0) > 1e-4
                ):
                    raise EaglFormatError("Invalid vertex skin influences")
                joint_rows.append(tuple(joint_values))
                weight_rows.append(tuple(float(value) for value in weight_values))
            joints_accessor = append_uint16(joint_rows, 4)
            weights_accessor = append_floats(weight_rows, 4, "VEC4")
            inverse_bind_accessor = append_floats(inverse_bind, 16, "MAT4")
            skin = {
                "inverseBindMatrices": inverse_bind_accessor,
                "joints": skin_nodes,
                "skeleton": root_children[0] if root_children else skin_nodes[0],
                "name": f"{name}_verified_skin",
            }
    else:
        nodes = [{"name": name, "mesh": 0}]

    document = {
        "asset": {"version": "2.0", "generator": "DefJamMobile independent EAGL PS2 importer"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": nodes,
        "meshes": [{"name": name, "primitives": [{
            "attributes": {
                "POSITION": position_accessor,
                "NORMAL": normal_accessor,
                "TEXCOORD_0": uv_accessor,
                **({"_EA_CANDIDATE_BLEND_WEIGHTS": blend_accessor} if blend_accessor is not None else {}),
                **({"_EA_VU_MATRIX_OFFSET": matrix_offset_accessor} if matrix_offset_accessor is not None else {}),
                **({"_EA_VU_MATRIX_SLOT": matrix_slot_accessor} if matrix_slot_accessor is not None else {}),
                **({"JOINTS_0": joints_accessor} if joints_accessor is not None else {}),
                **({"WEIGHTS_0": weights_accessor} if weights_accessor is not None else {})
            },
            "indices": index_accessor,
            "material": 0,
            "mode": 4,
            **({"skin": 0} if skin is not None else {})
        }]}],
        "materials": [{"name": "Def Jam native material preview", "doubleSided": True,
                       "pbrMetallicRoughness": {"baseColorFactor": [0.72, 0.72, 0.72, 1.0],
                                                "metallicFactor": 0.0, "roughnessFactor": 0.85}}],
        **({"skins": [skin]} if skin is not None else {}),
        "buffers": [{"byteLength": len(binary)}],
        "bufferViews": views,
        "accessors": accessors
    }
    json_chunk = json.dumps(document, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    json_chunk += b" " * ((4 - len(json_chunk) % 4) % 4)
    binary.extend(b"\0" * ((4 - len(binary) % 4) % 4))
    total = 12 + 8 + len(json_chunk) + 8 + len(binary)
    glb = bytearray(struct.pack("<4sII", b"glTF", 2, total))
    glb.extend(struct.pack("<I4s", len(json_chunk), b"JSON"))
    glb.extend(json_chunk)
    glb.extend(struct.pack("<I4s", len(binary), b"BIN\0"))
    glb.extend(binary)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise FileExistsError(f"Refusing to overwrite {path}")
    path.write_bytes(glb)


def export_entry(archive: Path, entry_name: str, output: Path) -> dict:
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
    if raw.startswith(b"\x10\xfb"):
        elf, consumed, trailing = decode_refpack(raw)
    else:
        elf, consumed, trailing = raw, len(raw), 0
    obj = EaglObject(elf)
    candidates = []
    for symbol in obj.symbols:
        if symbol.name.startswith("__Model:::"):
            mesh, details = decode_model(obj, symbol)
            candidates.append((mesh, symbol, details))
    if not candidates:
        raise EaglFormatError("No __Model symbols found in the selected EAGL object")
    mesh, symbol, details = max(candidates, key=lambda item: len(item[0].indices))
    candidate_skeleton = None
    try:
        probe = probe_elf_object(elf)
        hierarchy = probe.get("candidate_hierarchy", {})
        rest_pose = probe.get("candidate_rest_pose", {})
        transform = probe.get("candidate_transform_table", {})
        if (
            hierarchy.get("status") == "candidate_verified_by_matrix_relation"
            and rest_pose.get("status") == "candidate_rest_pose"
            and transform.get("matrix_count") == 13
        ):
            bone_entries = probe["bone_entries"]
            bones = rest_pose["bones"]
            names = [entry["symbol"].split(":::", 1)[-1] for entry in bone_entries]
            candidate_skeleton = {
                "names": names,
                "parents": [bone["parent"] for bone in bones],
                "local_matrices": [bone["local"] for bone in bones],
                "inverse_bind_matrices": [bone["inverse_bind"] for bone in bones],
                "verification": "candidate_verified_by_matrix_relation",
            }
    except (EaglFormatError, KeyError, ValueError, struct.error):
        candidate_skeleton = None
    output.parent.mkdir(parents=True, exist_ok=True)
    write_glb(output, mesh, symbol.name.split(":::", 1)[-1], candidate_skeleton)
    summary = {
        "schema": 1,
        "archive": archive.name,
        "entry": entry.name,
        "entry_index": entry.index,
        "compressed_size": len(raw),
        "decoded_elf_size": len(elf),
        "refpack_bytes_consumed": consumed,
        "refpack_trailing_bytes": trailing,
        "model": symbol.name,
        "vertices": len(mesh.positions),
        "triangles": len(mesh.indices) // 3,
        "source_normal_vertices": sum(1 for n in mesh.normals if sum(v * v for v in n) > 1e-8),
        "vu_matrix_offset_vertices": sum(1 for v in mesh.vu_matrix_offsets if v != 0xffffffff),
        "vu_matrix_palette_slots": len({v // 7 for v in mesh.vu_matrix_offsets if v != 0xffffffff and v % 7 == 0}) if mesh.vu_matrix_offsets and all(v == 0xffffffff or v % 7 == 0 for v in mesh.vu_matrix_offsets) else None,
        "vu_matrix_offset_stride_qwords": 7 if mesh.vu_matrix_offsets and all(v == 0xffffffff or v % 7 == 0 for v in mesh.vu_matrix_offsets) else None,
        "draw_calls": mesh.draws,
        "parts": mesh.parts,
        "textures_referenced": sorted(mesh.textures),
        "details": details,
        "candidate_skeleton": (
            {
                "status": "candidate_hierarchy_exported_no_skin",
                "bone_count": len(candidate_skeleton["names"]),
                "names": candidate_skeleton["names"],
                "observed_palette_slots": sorted({
                    value // 7 for value in mesh.vu_matrix_offsets
                    if value != 0xffffffff and value % 7 == 0
                }),
                "vertex_joint_mapping": "unresolved",
                "verification": candidate_skeleton["verification"],
                "boundary": "The skeleton hierarchy is a matrix-relation candidate; no JOINTS_0/WEIGHTS_0 skin is emitted until palette-to-bone influences are proven.",
            }
            if candidate_skeleton is not None else {"status": "not_exported"}
        ),
        "warnings": mesh.warnings
    }
    summary_path = output.with_suffix(".json")
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--entry", default="V2CP_120_0001_C.o")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        if not args.archive.is_file():
            raise FileNotFoundError(args.archive)
        summary = export_entry(args.archive, args.entry, args.output)
    except (OSError, ValueError, ShpsFormatError, struct.error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(summary, indent=2))
    print(f"GLB: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
