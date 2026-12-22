from pathlib import Path
import json, struct

BASE = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
IN = BASE / "reports/deep_pass_73"
OUT = BASE / "reports/deep_pass_74"
OUT.mkdir(parents=True, exist_ok=True)

p73 = json.loads((IN / "PASS73_SHPS_DECODE_AND_OFFSETS.json").read_text())
manifest = json.loads((BASE / "reports/deep_pass_46/PASS46_MANIFEST.json").read_text())
records = manifest if isinstance(manifest, list) else manifest.get("blocks", manifest.get("manifest", []))

def u32(d, off):
    return struct.unpack_from("<I", d, off)[0]

result = {"files": [], "errors": [], "totals": {}}
totals = {
    "files": 0, "directory_entries": 0, "manifest_matches": 0,
    "offset_matches": 0, "size_matches": 0, "bad_names": 0,
    "bad_offsets": 0, "eagl_blocks": 0
}

for sample in p73["samples"]:
    rel = sample["source"].replace("\\", "/")
    path = Path(sample["saved_decoded"])
    if not path.is_file():
        result["errors"].append({"source": rel, "error": "decoded file missing"})
        continue

    d = path.read_bytes()
    try:
        if d[:4] != b"SHPS":
            raise ValueError("SHPS signature missing")

        declared_size = u32(d, 4)
        count = u32(d, 8)
        table_start = 24
        table_end = table_start + count * 8

        if declared_size != len(d):
            raise ValueError(f"declared size {declared_size} != actual {len(d)}")
        if count > 10000 or table_end > len(d):
            raise ValueError("directory table out of bounds")

        entries = []
        for i in range(count):
            pos = table_start + i * 8
            raw_name = d[pos:pos+4]
            name = raw_name.decode("ascii", errors="replace")
            offset = u32(d, pos+4)
            valid_name = all(32 <= b < 127 for b in raw_name)
            if not valid_name:
                totals["bad_names"] += 1
            if offset < table_end or offset >= len(d):
                totals["bad_offsets"] += 1

            entries.append({
                "index": i, "name": name, "name_hex": raw_name.hex(),
                "offset": offset, "valid_name": valid_name
            })

        ordered = sorted(entries, key=lambda x: x["offset"])
        for i, e in enumerate(ordered):
            e["end_from_next_offset"] = (
                ordered[i+1]["offset"] if i+1 < len(ordered) else len(d)
            )
            e["span_to_next"] = e["end_from_next_offset"] - e["offset"]

        source_rows = [
            r for r in records
            if str(r.get("source", "")).replace("\\", "/") == rel
        ]
        manifest_by_name = {}
        for r in source_rows:
            manifest_by_name.setdefault(r["name"], []).append(r)

        checks = []
        for e in entries:
            candidates = manifest_by_name.get(e["name"], [])
            m = next((x for x in candidates if int(x["offset"]) == e["offset"]), None)
            check = {
                "name": e["name"], "directory_offset": e["offset"],
                "manifest_found": m is not None
            }
            if m:
                totals["manifest_matches"] += 1
                totals["offset_matches"] += int(int(m["offset"]) == e["offset"])
                manifest_size = int(m["block_size"])
                actual_span = e["span_to_next"]
                check.update({
                    "manifest_offset": int(m["offset"]),
                    "manifest_end": int(m["end"]),
                    "manifest_size": manifest_size,
                    "next_offset_span": actual_span,
                    "manifest_end_matches_next_offset":
                        int(m["end"]) == e["end_from_next_offset"],
                    "span_matches_manifest_size": actual_span == manifest_size
                })
                totals["size_matches"] += int(actual_span == manifest_size)

                block = d[int(m["offset"]):int(m["end"])]
                eagl = block.find(b"EAGL")
                check["eagl_relative_offset"] = eagl
                check["eagl_absolute_offset"] = (
                    int(m["offset"]) + eagl if eagl >= 0 else None
                )
                check["block_size"] = len(block)
                if eagl >= 0:
                    totals["eagl_blocks"] += 1
            checks.append(check)

        item = {
            "source": rel,
            "decoded_size": len(d),
            "declared_size": declared_size,
            "header_magic": d[12:16].decode("ascii", errors="replace"),
            "header_bytes_16_24": d[16:24].hex(" "),
            "directory_count": count,
            "directory_start": table_start,
            "directory_end": table_end,
            "directory_entries": entries,
            "entries_sorted_by_offset": ordered,
            "manifest_entry_count": len(source_rows),
            "checks": checks
        }
        result["files"].append(item)
        totals["files"] += 1
        totals["directory_entries"] += count

        print("\nFILE:", rel)
        print("SHPS size:", len(d), "directory entries:", count,
              "table:", table_start, "-", table_end)
        print("HEADER:", item["header_magic"], item["header_bytes_16_24"])
        print("NAME | DIR OFFSET | NEXT SPAN | MANIFEST | SIZE MATCH | EAGL")
        for e, c in zip(entries, checks):
            print(
                f'{e["name"]:4} | {e["offset"]:8} | '
                f'{e["span_to_next"]:9} | '
                f'{str(c["manifest_found"]):8} | '
                f'{str(c.get("span_matches_manifest_size")):10} | '
                f'{c.get("eagl_relative_offset")}'
            )

    except Exception as ex:
        result["errors"].append({"source": rel, "error": str(ex)})
        print("ERROR:", rel, ex)

result["totals"] = totals
result["errors_count"] = len(result["errors"])
dest = OUT / "PASS74_SHPS_FULL_DIRECTORY.json"
dest.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")

print("\n===== PASS74 TOTALS =====")
for k, v in totals.items():
    print(k, "=", v)
print("Errors:", len(result["errors"]))
print("JSON:", dest)
