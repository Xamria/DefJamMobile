#!/usr/bin/env python3
"""Inspect paired Def Jam motion resources without decoding animation semantics."""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path
from typing import Any

try:
    from .ea_motion_directory import bank_directory
    from .ea_model_inspect import ModelFormatError, parse_elf_object
    from .shps_extract import ShpsFormatError, decode_refpack
except ImportError:
    from ea_motion_directory import bank_directory
    from ea_model_inspect import ModelFormatError, parse_elf_object
    from shps_extract import ShpsFormatError, decode_refpack


def _decode_optional_refpack(raw: bytes) -> tuple[bytes, dict[str, Any]]:
    if raw.startswith(b"\x10\xfb"):
        decoded, consumed, trailing = decode_refpack(raw)
        return decoded, {
            "wrapped_refpack": True,
            "compressed_size": len(raw),
            "decoded_size": len(decoded),
            "bytes_consumed": consumed,
            "trailing_bytes": trailing,
        }
    return raw, {
        "wrapped_refpack": False,
        "compressed_size": len(raw),
        "decoded_size": len(raw),
        "bytes_consumed": len(raw),
        "trailing_bytes": 0,
    }


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def probe_mnl(raw: bytes) -> dict[str, Any]:
    wrapped = raw.startswith(b"\x10\xfb")
    if wrapped:
        decoded, consumed, trailing = decode_refpack(raw)
    else:
        decoded, consumed, trailing = raw, len(raw), 0

    result: dict[str, Any] = {
        "size": len(raw),
        "sha256": _sha256(raw),
        "prefix_hex": raw[:32].hex(),
        "wrapped_refpack": wrapped,
        "decoded_size": len(decoded),
        "bytes_consumed": consumed,
        "trailing_bytes": trailing,
        "status": "opaque_variant",
    }
    if len(decoded) < 9:
        result["reason"] = "too_short_for_counted_name_list"
        return result
    count = int.from_bytes(decoded[:4], "little")
    reserved = decoded[4:8]
    payload = decoded[8:]
    if reserved != bytes(4) or not payload.endswith(b"."):
        result["reason"] = "header_or_terminator_does_not_match_counted_ascii_variant"
        return result
    try:
        text = payload.decode("ascii")
    except UnicodeDecodeError:
        result["reason"] = "name_payload_is_not_ascii"
        return result
    names = text[:-1].split(".")
    if not all(name and all(ch.isalnum() or ch == "_" for ch in name) for name in names):
        result["reason"] = "name_tokens_do_not_match_ascii_identifier_pattern"
        return result
    suffix_groups: dict[str, set[str]] = {}
    unmatched_suffixes = 0
    for name in names:
        if len(name) > 2 and name[-2] == "_" and name[-1] in ("A", "B"):
            suffix_groups.setdefault(name[:-2], set()).add(name[-1])
        else:
            unmatched_suffixes += 1
    complete_ab_pairs = sum(suffixes == {"A", "B"} for suffixes in suffix_groups.values())
    result.update({
        "status": "counted_ascii_name_list",
        "declared_name_count": count,
        "parsed_name_count": len(names),
        "count_matches": count == len(names),
        "unique_name_count": len(set(names)),
        "duplicate_name_count": len(names) - len(set(names)),
        "ab_pair_group_count": len(suffix_groups),
        "complete_ab_pair_count": complete_ab_pairs,
        "incomplete_ab_pair_count": len(suffix_groups) - complete_ab_pairs,
        "names_without_ab_suffix": unmatched_suffixes,
        "first_names": names[:12],
        "last_names": names[-12:],
        "names": names,
    })
    return result


def probe_motion_pair(mnl_path: Path, ord_path: Path, orl_path: Path) -> dict[str, Any]:
    mnl_raw = mnl_path.read_bytes()
    ord_raw = ord_path.read_bytes()
    orl_raw = orl_path.read_bytes()

    ord_decoded, ord_decode = _decode_optional_refpack(ord_raw)
    orl_decoded, orl_decode = _decode_optional_refpack(orl_raw)
    combined_elf = ord_decoded + orl_decoded
    parsed = parse_elf_object(combined_elf)

    section_summary = [
        {
            "name": item["name"],
            "type": item["type"],
            "offset": item["offset"],
            "size": item["size"],
            "entry_size": item["entry_size"],
        }
        for item in parsed["sections"]
    ]
    named_symbols = [
        {
            "name": item["name"],
            "value": item["value"],
            "size": item["size"],
            "section_index": item["section_index"],
            "binding": item["info"] >> 4,
            "type": item["info"] & 15,
        }
        for item in parsed["symbols"] if item["name"]
    ]
    symbol_names = [item["name"] for item in named_symbols]
    relocation_types: dict[str, int] = {}
    relocation_sections: dict[str, dict[str, Any]] = {}
    referenced_symbols: dict[str, int] = {}
    for item in parsed["relocations"]:
        key = str(item["type"])
        relocation_types[key] = relocation_types.get(key, 0) + 1
        section = item["section"]
        summary = relocation_sections.setdefault(
            section, {"count": 0, "minimum_offset": None, "maximum_offset": None}
        )
        summary["count"] += 1
        summary["minimum_offset"] = (
            item["offset"] if summary["minimum_offset"] is None
            else min(summary["minimum_offset"], item["offset"])
        )
        summary["maximum_offset"] = (
            item["offset"] if summary["maximum_offset"] is None
            else max(summary["maximum_offset"], item["offset"])
        )
        if item["symbol"]:
            referenced_symbols[item["symbol"]] = referenced_symbols.get(item["symbol"], 0) + 1

    animation_bank_symbols = [
        item for item in named_symbols if item["name"].startswith("__AnimationBank:::")
    ]
    data_bytes = parsed["data_section"]
    data_section_evidence: dict[str, Any] = {
        "size": len(data_bytes),
        "sha256": _sha256(data_bytes),
    }
    if len(data_bytes) <= 64 * 1024:
        data_section_evidence["full_hex"] = data_bytes.hex()
    relocation_target_windows = []
    for item in parsed["relocations"]:
        if item["section"] != ".rel.data":
            continue
        offset = item["offset"]
        if offset < 0 or offset + 4 > len(data_bytes):
            continue
        window_start = max(0, offset - 8)
        window_end = min(len(data_bytes), offset + 12)
        relocation_target_windows.append({
            "offset": offset,
            "implicit_addend": struct.unpack_from("<I", data_bytes, offset)[0],
            "window_start": window_start,
            "window_hex": data_bytes[window_start:window_end].hex(),
        })
    animation_bank_windows = []
    for item in animation_bank_symbols:
        start = max(0, item["value"] - 64)
        end = min(len(data_bytes), item["value"] + max(item["size"], 1) + 64)
        animation_bank_windows.append({
            "symbol": item["name"],
            "window_offset": start,
            "window_size": end - start,
            "window_hex": data_bytes[start:end].hex(),
        })
    relocation_symbol_indices: dict[str, int] = {}
    for item in parsed["relocations"]:
        key = str(item["symbol_index"])
        relocation_symbol_indices[key] = relocation_symbol_indices.get(key, 0) + 1

    section_by_index = {item["index"]: item for item in parsed["sections"]}
    symtab = next((item for item in parsed["sections"] if item["name"] == ".symtab"), None)
    relocation_symbol_metadata = []
    if symtab is not None:
        strtab = next(
            (item for item in parsed["sections"] if item["name"] == ".strtab"),
            None,
        )
        if strtab is None:
            raise ModelFormatError("Motion object has no .strtab section")
        string_data = combined_elf[strtab["offset"]:strtab["offset"] + strtab["size"]]
        entry_size = symtab["entry_size"] or 16
        symbol_count = symtab["size"] // entry_size
        for symbol_index_text, reference_count in sorted(
            relocation_symbol_indices.items(), key=lambda item: int(item[0])
        ):
            symbol_index = int(symbol_index_text)
            if symbol_index >= symbol_count:
                raise ModelFormatError("Relocation references a symbol outside .symtab")
            pos = symtab["offset"] + symbol_index * entry_size
            name_offset, value, size = struct.unpack_from("<III", combined_elf, pos)
            info, other, section_index = struct.unpack_from("<BBH", combined_elf, pos + 12)
            if name_offset >= len(string_data):
                raise ModelFormatError("Symbol name offset is outside .strtab")
            name_end = string_data.find(b"\0", name_offset)
            if name_end < 0:
                raise ModelFormatError("Unterminated symbol name in .strtab")
            name = string_data[name_offset:name_end].decode("ascii", errors="replace")
            relocation_symbol_metadata.append({
                "symbol_index": symbol_index,
                "reference_count": reference_count,
                "name": name,
                "value": value,
                "size": size,
                "binding": info >> 4,
                "type": info & 15,
                "other": other,
                "section_index": section_index,
                "section_name": section_by_index.get(section_index, {}).get("name"),
            })

    relocation_offsets = [item["offset"] for item in parsed["relocations"]]
    implicit_addends = []
    invalid_relocation_targets = 0
    for item in parsed["relocations"]:
        if item["section"] != ".rel.data":
            continue
        offset = item["offset"]
        if offset < 0 or offset + 4 > len(data_bytes):
            invalid_relocation_targets += 1
            continue
        implicit_addends.append(struct.unpack_from("<I", data_bytes, offset)[0])
    addend_counts: dict[str, int] = {}
    for value in implicit_addends:
        key = str(value)
        addend_counts[key] = addend_counts.get(key, 0) + 1
    embedded_name_labels = []
    relocation_addend_set = set(implicit_addends)
    name_prefix = ord_path.stem.encode("ascii", errors="strict") + b"_"
    for offset in sorted(relocation_addend_set):
        if offset < 0 or not data_bytes.startswith(name_prefix, offset):
            continue
        name_end = data_bytes.find(b"\0", offset, min(len(data_bytes), offset + len(name_prefix) + 8))
        if name_end < 0:
            continue
        suffix = data_bytes[offset + len(name_prefix):name_end]
        if len(suffix) == 1 and 97 <= suffix[0] <= 122:
            embedded_name_labels.append({
                "offset": offset,
                "name": data_bytes[offset:name_end].decode("ascii"),
                "suffix": chr(suffix[0]),
                "referenced_by_relocation": True,
            })
    addend_summary = {
        "count": len(implicit_addends),
        "invalid_target_count": invalid_relocation_targets,
        "zero_count": sum(value == 0 for value in implicit_addends),
        "unique_value_count": len(addend_counts),
        "minimum_value": min(implicit_addends) if implicit_addends else None,
        "maximum_value": max(implicit_addends) if implicit_addends else None,
        "values_below_data_section_size": sum(
            value < len(data_bytes) for value in implicit_addends
        ),
        "most_common_values": [
            {"value": int(value), "count": count}
            for value, count in sorted(
                addend_counts.items(), key=lambda item: (-item[1], int(item[0]))
            )[:16]
        ],
    }
    markers = {}
    for marker in (b".data", b".shstrtab", b".strtab", b".symtab", b".rel.data", b"__Bone:::", b"__Skeleton:::"):
        markers[marker.decode("ascii")] = orl_decoded.count(marker)

    return {
        "schema": 1,
        "pair_stem": ord_path.stem,
        "mnl": probe_mnl(mnl_raw),
        "ord": {
            **ord_decode,
            "sha256_raw": _sha256(ord_raw),
            "sha256_decoded": _sha256(ord_decoded),
            "standalone_elf_header_present": ord_decoded.startswith(b"\x7fELF"),
            "standalone_parse_not_attempted": True,
        },
        "combined_elf": {
            "size": len(combined_elf),
            "sha256": _sha256(combined_elf),
            "elf_class": parsed["elf_class"],
            "endianness": parsed["endianness"],
            "elf_type": parsed["type"],
            "machine": parsed["machine"],
            "summary": parsed["summary"],
            "data_section_evidence": data_section_evidence,
            "relocation_target_windows": relocation_target_windows,
            "sections": section_summary,
            "named_symbol_count": len(symbol_names),
            "named_symbol_prefixes": sorted({
                name.split(":::", 1)[0] + ":::" for name in symbol_names if ":::" in name
            }),
            "named_symbols": named_symbols,
            "animation_bank_symbols": animation_bank_symbols,
            "animation_bank_directory": bank_directory(data_bytes, animation_bank_symbols, parsed["relocations"]),
            "animation_bank_data_windows": animation_bank_windows,
            "sample_named_symbols": symbol_names[:32],
            "relocation_type_counts": relocation_types,
            "relocation_sections": relocation_sections,
            "relocation_symbol_index_counts": relocation_symbol_indices,
            "relocation_symbol_metadata": relocation_symbol_metadata,
            "embedded_name_labels": embedded_name_labels,
            "relocation_implicit_addend_summary": addend_summary,
            "relocation_implicit_addends_first_32": implicit_addends[:32],
            "relocation_offsets_first_32": relocation_offsets[:32],
            "relocation_offsets_last_32": relocation_offsets[-32:],
            "most_referenced_symbols": sorted(
                ({"name": name, "count": count} for name, count in referenced_symbols.items()),
                key=lambda item: (-item["count"], item["name"]),
            )[:32],
            "sample_relocations": parsed["relocations"][:32],
            "interpretation": "Validated ELF assembled by concatenating the decoded ORD and ORL payloads in that order.",
        },
        "orl": {
            **orl_decode,
            "sha256_raw": _sha256(orl_raw),
            "sha256_decoded": _sha256(orl_decoded),
            "prefix_hex": orl_decoded[:96].hex(),
            "printable_ascii_ratio": (
                sum(32 <= value < 127 or value in (9, 10, 13) for value in orl_decoded)
                / len(orl_decoded) if orl_decoded else 0.0
            ),
            "marker_occurrences": markers,
            "interpretation": (
                "Companion bytes only; marker counts and prefixes are observations, "
                "not a decoded relocation or animation schema."
            ),
        },
        "interpretation_boundary": (
            "The concatenated ORD+ORL payload is validated as ELF32 little-endian MIPS ET_REL. "
            "This probe does not decode keyframes, timing, interpolation, bone channels "
            "or the semantic relationship between MNL, ORD and ORL."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mnl", type=Path)
    parser.add_argument("ord", type=Path)
    parser.add_argument("orl", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        result = probe_motion_pair(args.mnl, args.ord, args.orl)
    except (OSError, ModelFormatError, ShpsFormatError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    rendered = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        if args.output.exists():
            print(f"ERROR: refusing to overwrite {args.output}", file=sys.stderr)
            return 1
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
        print(f"Report: {args.output}")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
