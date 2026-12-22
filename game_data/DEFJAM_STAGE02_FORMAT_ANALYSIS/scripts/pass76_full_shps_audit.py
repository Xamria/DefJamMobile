from pathlib import Path
import ast
import json
import hashlib
import struct
from collections import Counter, defaultdict

BASE = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
ROOT = BASE / "extracted_big_containers"
P73 = BASE / "scripts/pass73_shps_decode_and_offsets.py"
MAN = BASE / "reports/deep_pass_46/PASS46_MANIFEST.json"
OUT = BASE / "reports/deep_pass_76"
OUT.mkdir(parents=True, exist_ok=True)

# Reuse the exact existing RefPack decoder from Pass73.
tree = ast.parse(P73.read_text())
func = next(
    n for n in tree.body
    if isinstance(n, ast.FunctionDef) and n.name == "decode_refpack"
)
module = ast.Module(body=[func], type_ignores=[])
ns = {}
exec(compile(module, str(P73), "exec"), ns)
decode_refpack = ns["decode_refpack"]

manifest_data = json.loads(MAN.read_text())
manifest = (
    manifest_data if isinstance(manifest_data, list)
    else manifest_data.get("blocks", manifest_data.get("manifest", []))
)

manifest_by_source = defaultdict(dict)
for r in manifest:
    src = str(r.get("source", "")).replace("\\", "/")
    key = (str(r.get("name", "")), int(r.get("offset", -1)))
    manifest_by_source[src][key] = r

files = sorted(ROOT.rglob("*.ssh"))
files += sorted(ROOT.rglob("*.SSH"))
files = sorted(set(files))

totals = Counter()
families = defaultdict(Counter)
errors = []
file_records = []
duplicate_decoded = defaultdict(list)
duplicate_compressed = defaultdict(list)
unknown_directory_names = Counter()
block_sizes = Counter()
header_counts = Counter()

for index, path in enumerate(files, 1):
    rel = path.relative_to(ROOT).as_posix()
    totals["files_seen"] += 1

    try:
        raw = path.read_bytes()
        compressed_hash = hashlib.sha256(raw).hexdigest()
        duplicate_compressed[compressed_hash].append(rel)

        dec, consumed, trailing = decode_refpack(raw)
        totals["decoded_ok"] += 1

        decoded_hash = hashlib.sha256(dec).hexdigest()
        duplicate_decoded[decoded_hash].append(rel)

        if len(dec) < 24 or dec[:4] != b"SHPS":
            totals["not_shps"] += 1
            file_records.append({
                "source": rel,
                "status": "NOT_SHPS",
                "decoded_size": len(dec),
                "decoded_sha256": decoded_hash
            })
            continue

        totals["shps_ok"] += 1

        declared_size = struct.unpack_from("<I", dec, 4)[0]
        count = struct.unpack_from("<I", dec, 8)[0]
        header_counts[count] += 1

        item = {
            "source": rel,
            "status": "OK",
            "compressed_size": len(raw),
            "decoded_size": len(dec),
            "declared_size": declared_size,
            "declared_size_match": declared_size == len(dec),
            "consumed": consumed,
            "trailing": trailing,
            "compressed_sha256": compressed_hash,
            "decoded_sha256": decoded_hash,
            "directory_count": count,
            "header_field_20_hex": dec[20:24].hex(),
            "pl_count": 0,
            "manifest_count": 0,
            "manifest_offset_matches": 0,
            "manifest_end_matches": 0,
            "manifest_size_matches": 0,
            "manifest_hash_matches": 0,
            "blocks": [],
            "directory_names": []
        }

        if count > 10000 or 24 + count * 8 > len(dec):
            raise ValueError(
                f"Directory out of bounds: count={count}, size={len(dec)}"
            )

        entries = []
        for i in range(count):
            pos = 24 + i * 8
            name_raw = dec[pos:pos+4]
            name = name_raw.decode("ascii", errors="replace")
            offset = struct.unpack_from("<I", dec, pos+4)[0]
            entries.append({
                "name": name,
                "offset": offset,
                "raw_name": name_raw.hex()
            })
            item["directory_names"].append(name)

        pl = [
            e for e in entries
            if len(e["name"]) == 4
            and e["name"].startswith("pl")
            and e["name"][2:].isdigit()
        ]
        pl.sort(key=lambda e: e["offset"])

        item["pl_count"] = len(pl)
        totals["pl_entries"] += len(pl)

        family = path.name.split("_")
        family_key = "_".join(family[:2]) if len(family) > 1 else path.stem
        fc = families[family_key]
        fc["files"] += 1
        fc["pl_entries"] += len(pl)
        fc["shps_files"] += 1

        seen_names = set()
        previous_offset = -1

        for i, e in enumerate(pl):
            name = e["name"]
            start = e["offset"]
            end = pl[i+1]["offset"] if i+1 < len(pl) else len(dec)

            valid = (
                0 <= start < end <= len(dec)
                and start >= 24 + count * 8
                and start > previous_offset
                and name not in seen_names
            )

            if not valid:
                totals["bad_pl_entries"] += 1

            previous_offset = start
            seen_names.add(name)

            if not valid:
                continue

            block = dec[start:end]
            size = len(block)
            digest = hashlib.sha256(block).hexdigest()
            block_sizes[size] += 1

            c = {
                "name": name,
                "offset": start,
                "end": end,
                "size": size,
                "sha256": digest,
                "eagl_offset": block.find(b"EAGL")
            }

            m = manifest_by_source.get(rel, {}).get((name, start))
            if m:
                item["manifest_count"] += 1
                totals["manifest_matches"] += 1

                offset_match = int(m["offset"]) == start
                end_match = int(m["end"]) == end
                size_match = int(m["block_size"]) == size
                hash_match = digest == str(m["block_sha256"])

                c.update({
                    "manifest_match": True,
                    "manifest_end": int(m["end"]),
                    "manifest_size": int(m["block_size"]),
                    "offset_match": offset_match,
                    "end_match": end_match,
                    "size_match": size_match,
                    "hash_match": hash_match
                })

                item["manifest_offset_matches"] += int(offset_match)
                item["manifest_end_matches"] += int(end_match)
                item["manifest_size_matches"] += int(size_match)
                item["manifest_hash_matches"] += int(hash_match)

                totals["manifest_offset_matches"] += int(offset_match)
                totals["manifest_end_matches"] += int(end_match)
                totals["manifest_size_matches"] += int(size_match)
                totals["manifest_hash_matches"] += int(hash_match)
            else:
                c["manifest_match"] = False

            item["blocks"].append(c)

        item["sentinel_buy_erts"] = any(
            e["name"] == "Buy" and e["offset"] == 0x53545245
            for e in entries
        )
        if item["sentinel_buy_erts"]:
            totals["sentinel_buy_erts"] += 1

        if len(pl) == 36:
            totals["files_with_36_pl"] += 1
        elif len(pl):
            totals["files_with_other_pl_count"] += 1
            fc["other_pl_count"] += 1
        else:
            totals["files_without_pl"] += 1

        if declared_size != len(dec):
            totals["declared_size_mismatch"] += 1
        if trailing:
            totals["trailing_data"] += 1

        file_records.append(item)

    except Exception as ex:
        totals["decode_or_parse_errors"] += 1
        errors.append({"source": rel, "error": str(ex)})
        file_records.append({
            "source": rel,
            "status": "ERROR",
            "error": str(ex)
        })

    if index % 250 == 0:
        print(
            f"Progress: {index}/{len(files)} files; "
            f"decoded={totals['decoded_ok']}; "
            f"SHPS={totals['shps_ok']}; "
            f"errors={totals['decode_or_parse_errors']}"
        )

# Duplicate groups
compressed_groups = [
    paths for paths in duplicate_compressed.values() if len(paths) > 1
]
decoded_groups = [
    paths for paths in duplicate_decoded.values() if len(paths) > 1
]

totals["unique_compressed_hashes"] = len(duplicate_compressed)
totals["compressed_duplicate_groups"] = len(compressed_groups)
totals["compressed_files_in_duplicate_groups"] = sum(map(len, compressed_groups))
totals["unique_decoded_hashes"] = len(duplicate_decoded)
totals["decoded_duplicate_groups"] = len(decoded_groups)
totals["decoded_files_in_duplicate_groups"] = sum(map(len, decoded_groups))
totals["manifest_records_total"] = len(manifest)

matched_sources = {
    f["source"] for f in file_records
    if f.get("manifest_count", 0) > 0
}
totals["files_with_manifest_matches"] = len(matched_sources)

report = {
    "pass": 76,
    "description": "Full recursive RefPack/SHPS directory and Pass46 manifest audit",
    "root": str(ROOT),
    "totals": dict(totals),
    "directory_count_distribution": dict(header_counts),
    "block_size_distribution": dict(block_sizes),
    "family_summary": {
        k: dict(v) for k, v in sorted(families.items())
    },
    "compressed_duplicate_groups": compressed_groups,
    "decoded_duplicate_groups": decoded_groups,
    "files": file_records,
    "errors": errors
}

dest = OUT / "PASS76_FULL_SHPS_AUDIT.json"
dest.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")

summary = OUT / "PASS76_SUMMARY.txt"
with summary.open("w") as f:
    f.write("PASS76 FULL SHPS AUDIT\n")
    f.write("=====================\n")
    for k, v in sorted(totals.items()):
        f.write(f"{k} = {v}\n")
    f.write("\nDirectory count distribution:\n")
    for k, v in sorted(header_counts.items()):
        f.write(f"{k}: {v}\n")
    f.write("\nBlock size distribution:\n")
    for k, v in sorted(block_sizes.items()):
        f.write(f"{k}: {v}\n")
    f.write("\nErrors:\n")
    for e in errors:
        f.write(f"{e['source']}: {e['error']}\n")

print("\n===== PASS76 TOTALS =====")
for k, v in sorted(totals.items()):
    print(f"{k} = {v}")

print("\nDirectory counts:", dict(header_counts))
print("Block sizes:", dict(block_sizes))
print("Errors:", len(errors))
print("JSON:", dest)
print("SUMMARY:", summary)
