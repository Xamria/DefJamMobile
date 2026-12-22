from pathlib import Path
import json, struct, hashlib

BASE = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
P73 = BASE / "reports/deep_pass_73/PASS73_SHPS_DECODE_AND_OFFSETS.json"
MAN = BASE / "reports/deep_pass_46/PASS46_MANIFEST.json"
OUT = BASE / "reports/deep_pass_75"
OUT.mkdir(parents=True, exist_ok=True)

samples = json.loads(P73.read_text())["samples"]
mdata = json.loads(MAN.read_text())
manifest = mdata if isinstance(mdata, list) else mdata.get("blocks", mdata.get("manifest", []))

result = {"files": [], "errors": []}
totals = {
    "files": 0, "pl_entries": 0, "manifest_matches": 0,
    "offset_matches": 0, "size_matches": 0,
    "end_matches": 0, "hash_matches": 0,
    "last_block_checks": 0, "sentinel_buy_erts": 0
}

for s in samples:
    rel = s["source"].replace("\\", "/")
    d = Path(s["saved_decoded"]).read_bytes()
    try:
        count = struct.unpack_from("<I", d, 8)[0]
        meta20 = d[20:24].hex()
        entries = []
        for i in range(count):
            pos = 24 + i * 8
            name = d[pos:pos+4].decode("ascii", errors="replace")
            rawoff = d[pos+4:pos+8]
            off = struct.unpack("<I", rawoff)[0]
            entries.append({"name": name, "offset": off, "raw_offset": rawoff.hex()})

        pl = [e for e in entries if len(e["name"]) == 4
              and e["name"].startswith("pl")
              and e["name"][2:].isdigit()]
        pl.sort(key=lambda x: x["offset"])

        rows = [r for r in manifest
                if str(r.get("source", "")).replace("\\", "/").endswith(rel)]
        by_name = {}
        for r in rows:
            by_name.setdefault(r["name"], []).append(r)

        checks = []
        for i, e in enumerate(pl):
            start = e["offset"]
            end = pl[i+1]["offset"] if i+1 < len(pl) else len(d)
            block = d[start:end]
            candidates = by_name.get(e["name"], [])
            m = next((r for r in candidates if int(r["offset"]) == start), None)

            c = {
                "name": e["name"], "offset": start, "derived_end": end,
                "derived_size": len(block), "manifest_found": m is not None,
                "eagl_relative": block.find(b"EAGL"),
                "sha256": hashlib.sha256(block).hexdigest()
            }
            if m:
                totals["manifest_matches"] += 1
                c.update({
                    "manifest_end": int(m["end"]),
                    "manifest_size": int(m["block_size"]),
                    "offset_match": int(m["offset"]) == start,
                    "end_match": int(m["end"]) == end,
                    "size_match": int(m["block_size"]) == len(block),
                    "manifest_sha256": m["block_sha256"],
                    "hash_match": hashlib.sha256(block).hexdigest() == m["block_sha256"]
                })
                totals["offset_matches"] += int(c["offset_match"])
                totals["end_matches"] += int(c["end_match"])
                totals["size_matches"] += int(c["size_match"])
                totals["hash_matches"] += int(c["hash_match"])
            if i == len(pl)-1:
                totals["last_block_checks"] += 1
            checks.append(c)

        buy = [e for e in entries if e["name"] == "Buy"]
        if buy and buy[0]["raw_offset"] == "45525453":
            totals["sentinel_buy_erts"] += 1

        item = {
            "source": rel, "decoded_size": len(d),
            "declared_count": count, "header_field_20_hex": meta20,
            "directory_entries": entries,
            "pl_entry_count": len(pl), "pl_checks": checks,
            "buy_entries": buy
        }
        result["files"].append(item)
        totals["files"] += 1
        totals["pl_entries"] += len(pl)

        print("\nFILE:", rel)
        print("count:", count, "field@20:", meta20,
              "PL entries:", len(pl), "BUY/ERTS:", bool(buy))
        for c in checks:
            print(
                c["name"], "offset", c["offset"],
                "size", c["derived_size"],
                "manifest", c["manifest_found"],
                "end", c.get("end_match"),
                "size_match", c.get("size_match"),
                "hash", c.get("hash_match"),
                "EAGL", c["eagl_relative"]
            )

    except Exception as ex:
        result["errors"].append({"source": rel, "error": str(ex)})
        print("ERROR:", rel, ex)

result["totals"] = totals
result["errors_count"] = len(result["errors"])
dest = OUT / "PASS75_SHPS_DIRECTORY_FIX.json"
dest.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")

print("\n===== PASS75 TOTALS =====")
for k, v in totals.items():
    print(k, "=", v)
print("Errors:", len(result["errors"]))
print("JSON:", dest)
