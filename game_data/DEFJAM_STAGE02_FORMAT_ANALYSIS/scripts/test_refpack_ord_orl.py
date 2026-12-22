import json
import struct
from pathlib import Path
from collections import Counter

BASE = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
ROOT = BASE / "extracted_big_containers"
DATA = json.loads((BASE / "evidence/DEEP_ORD_ORL_ANALYSIS.json").read_text())

def decode_refpack(data):
    if len(data) < 6 or data[:2] != b"\x10\xfb":
        raise ValueError("Not a 10FB RefPack stream")

    expected = int.from_bytes(data[2:5], "big")
    if expected <= 0:
        raise ValueError("Invalid decompressed size")

    src = 5
    out = bytearray()
    ended = False

    def take_literals(n):
        nonlocal src
        if src + n > len(data):
            raise ValueError("Literal run exceeds input")
        if len(out) + n > expected:
            raise ValueError("Output exceeds declared size")
        out.extend(data[src:src+n])
        src += n

    while src < len(data):
        cmd = data[src]
        src += 1

        if cmd < 0x80:
            if src >= len(data):
                raise ValueError("Truncated short-copy command")
            b1 = data[src]
            src += 1
            literals = cmd & 3
            length = ((cmd & 0x1c) >> 2) + 3
            distance = (((cmd & 0x60) << 3) | b1) + 1

        elif cmd < 0xc0:
            if src + 2 > len(data):
                raise ValueError("Truncated medium-copy command")
            b1, b2 = data[src], data[src+1]
            src += 2
            literals = (b1 >> 6) & 3
            length = (cmd & 0x3f) + 4
            distance = (((b1 & 0x3f) << 8) | b2) + 1

        elif cmd < 0xe0:
            if src + 3 > len(data):
                raise ValueError("Truncated long-copy command")
            b1, b2, b3 = data[src], data[src+1], data[src+2]
            src += 3
            literals = cmd & 3
            length = (((cmd & 0x0c) << 6) | b3) + 5
            distance = ((((cmd & 0x10) << 12) | (b1 << 8) | b2)) + 1

        elif cmd < 0xfc:
            literals = ((cmd & 0x1f) * 4) + 4
            take_literals(literals)
            continue

        else:
            literals = cmd & 3
            take_literals(literals)
            ended = True
            break

        take_literals(literals)

        if distance > len(out):
            raise ValueError(
                f"Back-reference before output start: distance={distance}, "
                f"output={len(out)}"
            )
        if len(out) + length > expected:
            raise ValueError("Back-reference exceeds declared output size")

        for _ in range(length):
            out.append(out[-distance])

    if not ended:
        raise ValueError("End marker not found")
    if len(out) != expected:
        raise ValueError(f"Size mismatch: got {len(out)}, expected {expected}")

    return bytes(out), src, len(data) - src

groups = {}
for f in DATA["file_details"]:
    if f["ext"] in (".ord", ".orl"):
        key = (str(Path(f["path"]).parent), f["stem"])
        groups.setdefault(key, {})[f["ext"]] = f["path"]

pairs = []
for key, g in groups.items():
    if ".ord" in g and ".orl" in g:
        pairs.append((key, g))

pairs.sort(key=lambda x: (x[0][0], x[0][1]))

out_dir = BASE / "samples" / "REFPACK_ORD_ORL_TEST"
out_dir.mkdir(parents=True, exist_ok=True)

stats = Counter()
errors = []
samples = []
total_in = 0
total_out = 0

for key, g in pairs:
    paths = {}
    for ext in (".ord", ".orl"):
        rel = g[ext]
        src_path = ROOT / rel
        raw = src_path.read_bytes()

        if not raw.startswith(b"\x10\xfb"):
            stats[f"{ext}_not_10fb"] += 1
            continue

        try:
            decoded, consumed, trailing = decode_refpack(raw)
            stats[f"{ext}_decoded"] += 1
            total_in += len(raw)
            total_out += len(decoded)

            if ext == ".ord" and decoded.startswith(b"\x7fELF"):
                stats["ord_decodes_to_elf"] += 1
            if ext == ".orl" and (
                b".data\x00" in decoded[:128] and
                b".shstrtab\x00" in decoded[:256]
            ):
                stats["orl_contains_elf_section_names"] += 1

            if trailing:
                stats[f"{ext}_trailing_bytes"] += 1

            paths[ext] = {
                "input": len(raw),
                "output": len(decoded),
                "consumed": consumed,
                "trailing": trailing,
                "first16": decoded[:16].hex(),
                "ascii_first64": "".join(
                    chr(c) if 32 <= c < 127 else "." for c in decoded[:64]
                )
            }

            # Save only the first ten complete pairs for inspection.
            if len(samples) < 10:
                safe = (key[0] + "/" + key[1]).replace("/", "__")
                dst = out_dir / f"{safe}{ext}.decoded"
                dst.write_bytes(decoded)
                paths[ext]["sample_file"] = str(dst)

        except Exception as e:
            stats[f"{ext}_failed"] += 1
            errors.append({
                "pair": [key[0], key[1]],
                "extension": ext,
                "error": str(e)
            })
            paths[ext] = {"error": str(e)}

    if ".ord" in paths and ".orl" in paths:
        samples.append({
            "directory": key[0],
            "stem": key[1],
            "ord": paths[".ord"],
            "orl": paths[".orl"]
        })

print("===== REFPACK VALIDATION =====")
print("Paired names:", len(pairs))
print("Results:", dict(stats))
print("Total compressed bytes decoded:", total_in)
print("Total decompressed bytes:", total_out)
print("Errors:", len(errors))

print("\n===== FIRST 10 DECODED PAIRS =====")
for r in samples[:10]:
    print("\n", r["directory"], r["stem"])
    for ext in ("ord", "orl"):
        x = r[ext]
        print(
            ext,
            "size:", x.get("input"), "->", x.get("output"),
            "first16:", x.get("first16"),
            "text:", x.get("ascii_first64")
        )

report = {
    "format": "EA RefPack 10FB",
    "pairs_found": len(pairs),
    "statistics": dict(stats),
    "compressed_bytes_decoded": total_in,
    "decompressed_bytes": total_out,
    "errors": errors,
    "sample_pairs": samples
}

dest = BASE / "evidence" / "REFPACK_ORD_ORL_VALIDATION.json"
dest.write_text(json.dumps(report, indent=2), encoding="utf-8")
print("\nJSON:", dest)
print("Decoded samples:", out_dir)
