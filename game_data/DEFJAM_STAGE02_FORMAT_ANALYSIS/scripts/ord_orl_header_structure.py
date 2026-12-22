import json
from pathlib import Path
from collections import Counter

BASE = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
SRC = BASE / "evidence/DEEP_ORD_ORL_ANALYSIS.json"
OUT = BASE / "evidence/ORD_ORL_HEADER_STRUCTURE.json"
REPORT = BASE / "reports/ORD_ORL_HEADER_STRUCTURE.md"

data = json.loads(SRC.read_text(encoding="utf-8"))
files = data["file_details"]

result = {
    "files": {},
    "interpretation": [
        "Byte patterns are structural observations, not decoded field meanings.",
        "Only the first 256 bytes are used for fixed-offset comparison."
    ]
}
lines = ["# ORD/ORL Header Structure", ""]

for ext in (".ord", ".orl"):
    group = [f for f in files if f["ext"] == ext]
    prefixes = [bytes.fromhex(f["prefix_256"]) for f in group]

    common = []
    for offset in range(256):
        values = [p[offset] for p in prefixes if len(p) > offset]
        counts = Counter(values)
        value, count = counts.most_common(1)[0]
        common.append({
            "offset": offset,
            "most_common_byte": f"{value:02x}",
            "count": count,
            "total": len(values),
            "ratio": round(count / len(values), 4)
        })

    stable = [x for x in common if x["ratio"] >= 0.95]
    ranges = []
    for item in stable:
        if not ranges or item["offset"] != ranges[-1][-1]["offset"] + 1:
            ranges.append([item])
        else:
            ranges[-1].append(item)

    blocks = {}
    for width in (4, 8, 16):
        found = Counter()
        for p in prefixes:
            for off in range(0, min(len(p)-width+1, 256)):
                found[(off, p[off:off+width].hex())] += 1
        blocks[str(width)] = [
            {"offset": off, "hex": hx, "count": n}
            for (off, hx), n in found.most_common(30)
            if n > 1
        ]

    markers = Counter()
    for f in group:
        for marker, offsets in f["markers"].items():
            for off in offsets:
                if off < 256:
                    markers[(marker, off)] += 1

    sizes = sorted(f["size"] for f in group)
    samples = []
    for f in sorted(group, key=lambda x: x["size"]):
        if len(samples) >= 3:
            break
        samples.append({
            "path": f["path"],
            "size": f["size"],
            "entropy": f["entropy"],
            "prefix_256": f["prefix_256"]
        })

    largest = sorted(group, key=lambda x: x["size"], reverse=True)[:3]

    result["files"][ext] = {
        "count": len(group),
        "size_min": sizes[0],
        "size_median": sizes[len(sizes)//2],
        "size_max": sizes[-1],
        "stable_byte_ranges": [
            {
                "start": r[0]["offset"],
                "end": r[-1]["offset"],
                "bytes": "".join(x["most_common_byte"] for x in r),
                "minimum_ratio": min(x["ratio"] for x in r)
            }
            for r in ranges
        ],
        "common_blocks": blocks,
        "marker_positions": [
            {"marker": m, "offset": o, "count": n}
            for (m, o), n in markers.most_common(50)
        ],
        "smallest_samples": samples,
        "largest_samples": [
            {
                "path": f["path"],
                "size": f["size"],
                "entropy": f["entropy"],
                "prefix_256": f["prefix_256"]
            }
            for f in largest
        ]
    }

    lines += [
        f"## {ext}",
        f"- Files: {len(group)}",
        f"- Size min/median/max: {sizes[0]} / {sizes[len(sizes)//2]} / {sizes[-1]}",
        "",
        "### Stable byte ranges (at least 95% agreement)"
    ]
    for r in result["files"][ext]["stable_byte_ranges"]:
        lines.append(
            f"- 0x{r['start']:02X}–0x{r['end']:02X}: "
            f"`{r['bytes']}` (agreement {r['minimum_ratio']})"
        )

    lines += ["", "### Frequent markers"]
    for x in result["files"][ext]["marker_positions"][:15]:
        lines.append(
            f"- {x['marker']} at 0x{x['offset']:X}: {x['count']} files"
        )

    lines += ["", "### Smallest examples"]
    for f in samples:
        lines.append(f"- `{f['path']}` — {f['size']} bytes")

    lines += ["", "### Largest examples"]
    for f in largest:
        lines.append(f"- `{f['path']}` — {f['size']} bytes")

OUT.write_text(json.dumps(result, indent=2), encoding="utf-8")
REPORT.write_text("\n".join(lines), encoding="utf-8")

print("===== ORD/ORL HEADER STRUCTURE =====")
for ext, info in result["files"].items():
    print("\n", ext)
    print("Files:", info["count"])
    print("Size min/median/max:",
          info["size_min"], info["size_median"], info["size_max"])
    print("Stable byte ranges:")
    for r in info["stable_byte_ranges"][:15]:
        print(f"  {r['start']:03X}-{r['end']:03X}: {r['bytes']}")
    print("Frequent markers:")
    for x in info["marker_positions"][:10]:
        print(" ", x)
print("\nJSON:", OUT)
print("Report:", REPORT)
