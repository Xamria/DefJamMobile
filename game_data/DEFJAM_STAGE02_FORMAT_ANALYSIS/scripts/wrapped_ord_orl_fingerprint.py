import json
from pathlib import Path
from collections import Counter
import math

BASE = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
ROOT = BASE / "extracted_big_containers"

data = json.loads((BASE / "evidence/DEEP_ORD_ORL_ANALYSIS.json").read_text())
groups = {}

for f in data["file_details"]:
    key = (str(Path(f["path"]).parent), f["stem"])
    groups.setdefault(key, {})[f["ext"]] = f["path"]

pairs = []
for key, g in groups.items():
    if ".ord" in g and ".orl" in g:
        a = ROOT / g[".ord"]
        b = ROOT / g[".orl"]
        if a.read_bytes()[:4] != b"\x7fELF":
            pairs.append((key, a, b))

pairs.sort(key=lambda x: x[1].stat().st_size)

if pairs:
    indexes = sorted(set([
        0, len(pairs)//4, len(pairs)//2,
        3*len(pairs)//4, len(pairs)-1
    ]))
else:
    indexes = []

def ent(data):
    c = Counter(data)
    n = len(data)
    return round(-sum((v/n)*math.log2(v/n) for v in c.values()), 4) if n else 0

def dump(path):
    b = path.read_bytes()
    print("\n", path.relative_to(ROOT))
    print("SIZE:", len(b), "ENTROPY:", ent(b))
    print("FIRST 128:", b[:128].hex(" "))
    print("FIRST 32 ASCII:", "".join(chr(x) if 32 <= x < 127 else "." for x in b[:32]))
    print("10FB OFFSETS:", [i for i in range(min(len(b),4096)-1) if b[i:i+2] == b"\x10\xfb"][:20])

for i in indexes:
    key, a, b = pairs[i]
    print("\n" + "="*65)
    print("PAIR:", key, "SAMPLE:", i+1, "/", len(pairs))
    dump(a)
    dump(b)

print("\n===== ORD HEADER BYTE CONSISTENCY =====")
ord_data = [(ROOT / g[".ord"]).read_bytes()[:64]
            for g in groups.values() if ".ord" in g and ".orl" in g]
for off in range(16):
    c = Counter(x[off] for x in ord_data if len(x) > off)
    print(f"ORD byte {off:02X}: {c.most_common(5)}")

print("\n===== ORL HEADER BYTE CONSISTENCY =====")
orl_data = [(ROOT / g[".orl"]).read_bytes()[:64]
            for g in groups.values() if ".orl" in g and ".ord" in g]
for off in range(16):
    c = Counter(x[off] for x in orl_data if len(x) > off)
    print(f"ORL byte {off:02X}: {c.most_common(5)}")

print("\nNon-ELF pairs analyzed:", len(pairs))
