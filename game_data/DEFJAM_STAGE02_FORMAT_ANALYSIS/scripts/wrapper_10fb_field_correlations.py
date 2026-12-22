import json, struct
from pathlib import Path
from collections import Counter
import statistics

BASE = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
ROOT = BASE / "extracted_big_containers"
DATA = json.loads((BASE / "evidence/DEEP_ORD_ORL_ANALYSIS.json").read_text())

groups = {}
for f in DATA["file_details"]:
    if f["ext"] in (".ord", ".orl"):
        key = (str(Path(f["path"]).parent), f["stem"])
        groups.setdefault(key, {})[f["ext"]] = f["path"]

rows = []
for key, g in groups.items():
    if ".ord" not in g or ".orl" not in g:
        continue

    a = (ROOT / g[".ord"]).read_bytes()
    b = (ROOT / g[".orl"]).read_bytes()

    if not a.startswith(b"\x10\xfb") or not b.startswith(b"\x10\xfb"):
        continue

    row = {
        "path": key[0],
        "name": key[1],
        "ord_size": len(a),
        "orl_size": len(b),
        "ord": a,
        "orl": b
    }

    # Проверяем несколько вариантов endian для полей заголовка.
    for off in (2, 3, 4, 5, 6, 7, 8, 10, 12, 14, 16):
        if off + 4 <= len(a):
            row[f"ord_{off:02x}_le"] = int.from_bytes(a[off:off+4], "little")
            row[f"ord_{off:02x}_be"] = int.from_bytes(a[off:off+4], "big")
        if off + 4 <= len(b):
            row[f"orl_{off:02x}_le"] = int.from_bytes(b[off:off+4], "little")
            row[f"orl_{off:02x}_be"] = int.from_bytes(b[off:off+4], "big")

    rows.append(row)

def describe(label, values):
    values = [x for x in values if x is not None]
    if not values:
        return
    c = Counter(values)
    print(
        label,
        "unique=", len(c),
        "most_common=", c.most_common(8),
        "min=", min(values),
        "median=", int(statistics.median(values)),
        "max=", max(values)
    )

print("===== 10FB FIELD CORRELATIONS =====")
print("Pairs:", len(rows))

for field in (
    "ord_02_le", "ord_02_be",
    "ord_03_le", "ord_03_be",
    "ord_04_le", "ord_04_be",
    "ord_05_le", "ord_05_be",
    "orl_02_le", "orl_02_be",
    "orl_03_le", "orl_03_be",
    "orl_04_le", "orl_04_be",
    "orl_05_le", "orl_05_be"
):
    describe(field, [r.get(field) for r in rows])

print("\n===== SIZE RELATIONSHIPS =====")
for field in ("ord_size", "orl_size"):
    describe(field, [r[field] for r in rows])

for field in ("ord_02_le", "ord_02_be", "ord_03_le", "ord_03_be",
              "orl_02_le", "orl_02_be", "orl_03_le", "orl_03_be"):
    exact = sum(r.get(field) == r["ord_size"] for r in rows)
    exact_orl = sum(r.get(field) == r["orl_size"] for r in rows)
    exact_total = sum(r.get(field) == r["ord_size"] + r["orl_size"] for r in rows)
    print(field, "equals ORD size:", exact,
          "ORL size:", exact_orl, "combined:", exact_total)

print("\n===== RESOURCE NAME MATCHES =====")
matches = 0
for r in rows:
    name = r["name"].encode("ascii", "ignore")
    found = name in r["ord"][:256]
    matches += found
    if found:
        print("MATCH:", r["name"], "in", r["path"])

print("Names found in first 256 bytes:", matches, "/", len(rows))

print("\n===== SAMPLE RAW HEADER FIELDS =====")
for r in rows[:12]:
    print(
        r["path"], r["name"],
        "ORD:", r["ord"][:32].hex(),
        "ORL:", r["orl"][:32].hex(),
        "sizes:", r["ord_size"], r["orl_size"]
    )

out = {
    "pairs": len(rows),
    "fields": [
        {k: v for k, v in r.items() if k not in ("ord", "orl")}
        for r in rows
    ]
}
path = BASE / "evidence/WRAPPER_10FB_FIELD_CORRELATIONS.json"
path.write_text(json.dumps(out, indent=2), encoding="utf-8")
print("\nJSON:", path)
