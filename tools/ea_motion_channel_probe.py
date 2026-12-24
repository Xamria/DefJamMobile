#!/usr/bin/env python3
"""Probe candidate motion time arrays in BLAZIN animation-bank data.

This tool deliberately stops before assigning channel, bone, quaternion or
transform semantics.  It reports bank-directory descriptors and monotonic
little-endian u16 sequences that are plausible keyframe-time candidates.
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path
from typing import Any

try:
    from .ea_motion_probe import probe_motion_pair
    from .ea_motion_probe import _decode_optional_refpack
    from .ea_model_inspect import parse_elf_object
except ImportError:
    from ea_motion_probe import probe_motion_pair
    from ea_motion_probe import _decode_optional_refpack
    from ea_model_inspect import parse_elf_object


def candidate_u16_time_arrays(data: bytes, minimum_count: int = 8) -> list[dict[str, Any]]:
    arrays = []
    at = 0
    while at + 2 * minimum_count <= len(data):
        first = struct.unpack_from("<H", data, at)[0]
        if first != 0:
            at += 2
            continue
        values = [0]
        end = at
        for end in range(at + 2, len(data) - 1, 2):
            value = struct.unpack_from("<H", data, end)[0]
            if value <= values[-1] or value > 65535:
                break
            values.append(value)
        if len(values) >= minimum_count:
            arrays.append({
                "offset": at,
                "byte_length": len(values) * 2,
                "key_count": len(values),
                "minimum": 0,
                "maximum": values[-1],
                "candidate_values": values,
                "candidate_30fps_seconds": values[-1] / 30.0,
            })
            at = end
        else:
            at += 2
    return arrays


def probe_motion_channels(mnl_path: Path, ord_path: Path, orl_path: Path) -> dict[str, Any]:
    report = probe_motion_pair(mnl_path, ord_path, orl_path)
    elf = report["combined_elf"]
    ord_raw = ord_path.read_bytes()
    orl_raw = orl_path.read_bytes()
    ord_decoded, _ = _decode_optional_refpack(ord_raw)
    orl_decoded, _ = _decode_optional_refpack(orl_raw)
    data_bytes = parse_elf_object(ord_decoded + orl_decoded)["data_section"]
    arrays = candidate_u16_time_arrays(data_bytes)
    directories = elf["animation_bank_directory"]
    return {
        "schema": 1,
        "pair_stem": report["pair_stem"],
        "data_section_sha256": elf["data_section_evidence"]["sha256"],
        "candidate_time_arrays": arrays,
        "bank_directory": directories,
        "interpretation_boundary": (
            "Monotonic u16 sequences are candidate keyframe-time arrays only; "
            "channel names, interpolation, bone mappings and transforms are unverified."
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
        report = probe_motion_channels(args.mnl, args.ord, args.orl)
    except (OSError, ValueError, struct.error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if args.output:
        if args.output.exists():
            print(f"ERROR: refusing to overwrite {args.output}", file=sys.stderr)
            return 1
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"Report: {args.output}")
    else:
        print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
