#!/usr/bin/env python3
"""Audit temporal ordering of candidate VIF table references in probe JSON."""
import argparse
import json
from pathlib import Path


def audit(model):
    total = missing = changed = 0
    for draw in model["draws"]:
        if not draw.get("dma_provenance", {}).get("matches_existing_stream", False):
            continue
        rows = draw["unpacks"]
        tables = [r for r in rows if r["format"] == 12 and
                  r["vu_address"] == 4 and not r["tops"]]
        key = lambda r: (r["batch_index"], r["stream_offset"])
        for aux in rows:
            if aux["format"] != 12 or aux["vu_address"] != 124:
                continue
            total += aux["count"]
            previous = [t for t in tables if key(t) <= key(aux)]
            batch_only = [t for t in tables if t["batch_index"] <= aux["batch_index"]]
            if not previous:
                missing += aux["count"]
            elif batch_only and key(max(previous, key=key)) != key(max(batch_only, key=key)):
                changed += aux["count"]
    return dict(aux_records=total, no_preceding_table=missing,
                different_table_from_batch_only=changed)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("reports", nargs="+", type=Path)
    args = p.parse_args()
    result = {}
    for path in args.reports:
        data = json.loads(path.read_text(encoding="utf-8"))
        result[path.name] = {m["name"]: audit(m) for m in data["models"]}
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
