#!/usr/bin/env python3
"""Batch-probe real EAGL model objects from BIGF/BIG4 archives.

Only JSON evidence maps are emitted. Original archives and extracted object
bytes remain untouched; this tool does not decode vertex/index/skin layouts.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path
from typing import Any

try:
    from .ea_model_inspect import ModelFormatError, parse_elf_object
    from .ea_model_probe import probe_elf_object
    from .resource_import import read_archive_index
    from .shps_extract import ShpsFormatError, decode_refpack
except ImportError:
    from ea_model_inspect import ModelFormatError, parse_elf_object
    from ea_model_probe import probe_elf_object
    from resource_import import read_archive_index
    from shps_extract import ShpsFormatError, decode_refpack


def probe_archive(
    archive_path: Path,
    output_root: Path,
    max_candidates: int = 500,
    max_models: int = 8,
) -> dict[str, Any]:
    if max_candidates < 1 or max_models < 1:
        raise ValueError("candidate/model limits must be positive")
    magic, entries = read_archive_index(archive_path)
    candidates = [entry for entry in entries if entry.name.lower().endswith(".o")]
    reports: list[dict[str, Any]] = []
    failures: dict[str, int] = {}
    examined = 0

    for entry in candidates[:max_candidates]:
        examined += 1
        with archive_path.open("rb") as stream:
            stream.seek(entry.offset)
            wrapped = stream.read(entry.size)
        try:
            decoded, consumed, trailing = decode_refpack(wrapped)
            parsed = parse_elf_object(decoded)
            if parsed["summary"]["model_count"] == 0:
                continue
            report = probe_elf_object(decoded)
        except (ModelFormatError, ShpsFormatError, ValueError, struct.error) as exc:
            key = type(exc).__name__
            failures[key] = failures.get(key, 0) + 1
            continue

        report_name = f"{entry.index:05d}_{Path(entry.name).name}.json"
        report_path = output_root / archive_path.stem / report_name
        report_path.parent.mkdir(parents=True, exist_ok=True)
        data_path = report_path.with_suffix(".data.bin")
        data_section = parsed["data_section"]
        data_path.write_bytes(data_section)
        report["source"] = {
            "archive": archive_path.name,
            "archive_magic": magic,
            "entry_index": entry.index,
            "entry_name": entry.name,
            "entry_offset": entry.offset,
            "compressed_size": len(wrapped),
            "decoded_size": len(decoded),
            "refpack_bytes_consumed": consumed,
            "refpack_trailing_bytes": trailing,
            "data_section_file": data_path.relative_to(output_root).as_posix(),
            "data_section_size": len(data_section),
            "data_section_sha256": hashlib.sha256(data_section).hexdigest(),
        }
        report_path.write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        reports.append({
            "entry_index": entry.index,
            "entry_name": entry.name,
            "report": report_path.relative_to(output_root).as_posix(),
            "model_anchor_count": report["summary"]["model_anchor_count"],
            "bbox_anchor_count": report["summary"]["bbox_anchor_count"],
            "relocation_count": report["summary"]["relocation_count"],
        })
        if len(reports) >= max_models:
            break

    return {
        "archive": archive_path.name,
        "magic": magic,
        "entry_count": len(entries),
        "object_candidates": len(candidates),
        "candidates_examined": examined,
        "model_objects_probed": len(reports),
        "decode_or_parse_failures": failures,
        "models": reports,
        "candidate_limit_reached": examined == max_candidates and len(reports) < max_models,
    }


def probe_archives(
    archive_paths: list[Path],
    output_root: Path,
    max_candidates: int = 500,
    max_models: int = 8,
) -> dict[str, Any]:
    if output_root.exists():
        raise FileExistsError(f"Refusing to overwrite existing output: {output_root}")
    output_root.mkdir(parents=True)
    results = [
        probe_archive(path, output_root, max_candidates, max_models)
        for path in archive_paths
    ]
    bone_groups: dict[int, list[dict[str, Any]]] = {}
    for archive_result in results:
        for model in archive_result["models"]:
            report = json.loads((output_root / model["report"]).read_text(encoding="utf-8"))
            bone_table = report.get("bone_table", {})
            if bone_table.get("status") != "verified":
                continue
            count = bone_table["record_count"]
            bone_groups.setdefault(count, []).append({
                "archive": archive_result["archive"],
                "entry_name": model["entry_name"],
                "report": model["report"],
                "ordered_bone_symbols": [entry["symbol"] for entry in report.get("bone_entries", [])],
                "skeleton_header_words_u32": (
                    report.get("skeleton_header") or {}
                ).get("raw_words_u32"),
                "interstitial_word_3_candidate_values": (
                    report.get("candidate_transform_table") or {}
                ).get("interstitial_word_3_candidate_values"),
            })
    skeleton_comparisons = []
    for count, models in sorted(bone_groups.items()):
        names = [item["ordered_bone_symbols"] for item in models]
        headers = [item["skeleton_header_words_u32"] for item in models]
        parent_maps = [item["interstitial_word_3_candidate_values"] for item in models]
        skeleton_comparisons.append({
            "bone_count": count,
            "model_count": len(models),
            "models": [
                {"archive": item["archive"], "entry_name": item["entry_name"], "report": item["report"]}
                for item in models
            ],
            "same_ordered_bone_symbols": bool(names) and all(value == names[0] for value in names),
            "same_raw_skeleton_header": bool(headers) and all(value == headers[0] for value in headers),
            "same_interstitial_word_3_candidates": (
                bool(parent_maps) and parent_maps[0] is not None
                and all(value == parent_maps[0] for value in parent_maps)
            ),
            "interpretation": "Exact byte/label comparison only; does not establish parent-child relationships or transform semantics.",
        })
    summary = {
        "schema": 1,
        "skeleton_comparisons": skeleton_comparisons,
        "archives": len(results),
        "object_candidates_examined": sum(item["candidates_examined"] for item in results),
        "model_objects_probed": sum(item["model_objects_probed"] for item in results),
        "relocations_mapped": sum(
            model["relocation_count"]
            for item in results for model in item["models"]
        ),
        "interpretation_boundary": (
            "ELF metadata and relocation mapping only; vertex, index, UV, normal, "
            "skin-weight and primitive-topology layouts are not decoded."
        ),
        "results": results,
    }
    (output_root / "batch_model_probe.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("archives", nargs="+", type=Path)
    parser.add_argument("--max-candidates", type=int, default=500)
    parser.add_argument("--max-models", type=int, default=8)
    args = parser.parse_args()
    try:
        result = probe_archives(
            args.archives, args.output, args.max_candidates, args.max_models
        )
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({
        key: result[key] for key in (
            "archives", "object_candidates_examined", "model_objects_probed",
            "relocations_mapped"
        )
    }, indent=2))
    print(f"Report: {args.output / 'batch_model_probe.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
