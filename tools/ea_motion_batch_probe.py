#!/usr/bin/env python3
"""Batch-probe every named BLAZIN motion object without changing source files."""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

try:
    from .ea_model_inspect import ModelFormatError
    from .ea_motion_probe import probe_motion_pair, probe_mnl
    from .shps_extract import ShpsFormatError
except ImportError:
    from ea_model_inspect import ModelFormatError
    from ea_motion_probe import probe_motion_pair, probe_mnl
    from shps_extract import ShpsFormatError


def probe_motion_batch(mnl_path: Path, objects_dir: Path) -> dict[str, Any]:
    if not mnl_path.is_file():
        raise FileNotFoundError(mnl_path)
    if not objects_dir.is_dir():
        raise NotADirectoryError(objects_dir)

    mnl = probe_mnl(mnl_path.read_bytes())
    if mnl.get("status") != "counted_ascii_name_list" or not mnl.get("count_matches"):
        raise ValueError("BLAZIN MNL did not decode to a validated counted name list")

    names = mnl["names"]
    groups: dict[str, set[str]] = {}
    for name in names:
        if len(name) > 2 and name[-2] == "_" and name[-1] in ("A", "B"):
            groups.setdefault(name[:-2], set()).add(name[-1])

    records: list[dict[str, Any]] = []
    missing: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    relocation_counts: Counter[str] = Counter()
    data_sizes: list[int] = []
    data_hashes: set[str] = set()

    for stem in names:
        ord_path = objects_dir / f"{stem}.ord"
        orl_path = objects_dir / f"{stem}.orl"
        absent = [suffix for suffix, path in (("ord", ord_path), ("orl", orl_path))
                  if not path.is_file()]
        if absent:
            missing.append({"name": stem, "missing": absent})
            continue

        try:
            report = probe_motion_pair(mnl_path, ord_path, orl_path)
        except (OSError, ModelFormatError, ShpsFormatError, ValueError) as exc:
            errors.append({"name": stem, "error": str(exc)})
            continue

        elf = report["combined_elf"]
        addends = elf["relocation_implicit_addend_summary"]
        data_evidence = elf["data_section_evidence"]
        data_size = data_evidence["size"]
        data_sizes.append(data_size)
        data_hashes.add(data_evidence["sha256"])
        relocation_count = elf["summary"]["relocation_count"]
        relocation_counts[str(relocation_count)] += 1
        records.append({
            "name": stem,
            "ord_decoded_size": report["ord"]["decoded_size"],
            "orl_decoded_size": report["orl"]["decoded_size"],
            "elf_size": elf["size"],
            "data_section_size": data_size,
            "data_section_sha256": data_evidence["sha256"],
            "relocation_count": relocation_count,
            "relocation_type_counts": elf["relocation_type_counts"],
            "relocation_symbol_metadata": elf["relocation_symbol_metadata"],
            "implicit_addends": addends,
            "animation_bank_symbols": elf["animation_bank_symbols"],
            "embedded_name_labels": elf["embedded_name_labels"],
        })

    summary = {
        "mnl_name_count": len(names),
        "unique_name_count": len(set(names)),
        "ab_pair_group_count": len(groups),
        "complete_ab_pair_count": sum(value == {"A", "B"} for value in groups.values()),
        "incomplete_ab_pair_count": sum(value != {"A", "B"} for value in groups.values()),
        "objects_probed": len(records),
        "objects_missing": len(missing),
        "objects_with_errors": len(errors),
        "relocation_count_distribution": dict(sorted(
            relocation_counts.items(), key=lambda item: int(item[0])
        )),
        "data_section_size_min": min(data_sizes) if data_sizes else None,
        "data_section_size_max": max(data_sizes) if data_sizes else None,
        "unique_data_section_hash_count": len(data_hashes),
    }
    return {
        "schema": 1,
        "mnl": {
            "size": mnl["size"],
            "sha256": mnl["sha256"],
            "decoded_size": mnl["decoded_size"],
            "declared_name_count": mnl["declared_name_count"],
            "names": names,
        },
        "summary": summary,
        "objects": records,
        "missing": missing,
        "errors": errors,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mnl", type=Path)
    parser.add_argument("objects_dir", type=Path,
                        help="Directory containing the BLAZIN .ord and .orl files")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        result = probe_motion_batch(args.mnl, args.objects_dir)
    except (OSError, ValueError) as exc:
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
    print(json.dumps(result["summary"], indent=2))
    return 0 if result["summary"]["objects_probed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
