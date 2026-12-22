import os, json, csv, hashlib, struct, time
from pathlib import Path
from collections import defaultdict, Counter

root = Path(os.environ["GAME"]).resolve()
out = Path(os.environ["OUT"])
records, errors = [], []

def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            b = f.read(1024 * 1024)
            if not b:
                break
            h.update(b)
    return h.hexdigest()

def identify(path):
    try:
        with path.open("rb") as f:
            b = f.read(64)
        if b.startswith(b"\x7fELF"): return "ELF"
        if b.startswith(b"BIGF"): return "BIGF"
        if b.startswith(b"BIG4"): return "BIG4"
        if b.startswith(b"PK\x03\x04"): return "ZIP"
        if b.startswith(b"\x1f\x8b"): return "GZIP"
        if b.startswith(b"RIFF"): return "RIFF"
        if b.startswith(b"FORM"): return "FORM"
        if b.startswith(b"VAGp"): return "VAG"
        if b.startswith(b"PS2D"): return "PS2D"
        if b.startswith(b"<?xml") or b.lstrip().startswith(b"<"):
            return "XML/TEXT CANDIDATE"
        if not b: return "EMPTY"
        if b"\0" not in b: return "TEXT CANDIDATE"
        return "UNKNOWN BINARY"
    except Exception:
        return "UNREADABLE"

for base, dirs, files in os.walk(root, followlinks=False):
    dirs.sort()
    files.sort()
    for name in files:
        p = Path(base) / name
        rel = str(p.relative_to(root))
        try:
            st = p.lstat()
            if p.is_symlink():
                records.append({
                    "path": rel, "type": "SYMLINK",
                    "size": st.st_size, "sha256": None,
                    "signature": None
                })
                continue
            if not p.is_file():
                continue
            digest = sha256(p)
            records.append({
                "path": rel,
                "extension": p.suffix.lower(),
                "size": st.st_size,
                "sha256": digest,
                "signature": identify(p)
            })
        except Exception as e:
            errors.append({"path": rel, "error": str(e)})

records.sort(key=lambda x: x["path"])
groups = defaultdict(list)
for r in records:
    if r.get("sha256"):
        groups[r["sha256"]].append(r["path"])

duplicates = [
    {"sha256": k, "paths": v}
    for k, v in groups.items() if len(v) > 1
]

extensions = Counter(r.get("extension", "") for r in records)
signatures = Counter(r.get("signature", "") for r in records)
total_bytes = sum(r.get("size", 0) for r in records)

(out / "INVENTORY.json").write_text(
    json.dumps(records, indent=2), encoding="utf-8"
)
(out / "DUPLICATES.json").write_text(
    json.dumps(duplicates, indent=2), encoding="utf-8"
)
(out / "UNKNOWN_FILES.json").write_text(
    json.dumps([r for r in records if r.get("signature") in
                ("UNKNOWN BINARY", "UNREADABLE")], indent=2),
    encoding="utf-8"
)
(out / "DIRECTORY_TREE.txt").write_text(
    "\n".join(sorted({str(Path(r["path"]).parent)
                     for r in records})), encoding="utf-8"
)

with (out / "INVENTORY.csv").open("w", newline="", encoding="utf-8") as f:
    fields = ["path", "extension", "size", "sha256", "signature", "type"]
    w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
    w.writeheader()
    w.writerows(records)

report = [
    "# DEF JAM — STAGE 01 INVENTORY",
    "",
    f"Root: {root}",
    f"Files scanned: {len(records)}",
    f"Total bytes: {total_bytes}",
    f"Total GiB: {total_bytes / 1024**3:.4f}",
    f"Duplicate groups: {len(duplicates)}",
    f"Read errors: {len(errors)}",
    "",
    "## Extensions",
]
report += [f"- {k or '[no extension]'}: {v}"
           for k, v in sorted(extensions.items())]
report += ["", "## Detected signatures"]
report += [f"- {k}: {v}" for k, v in sorted(signatures.items())]
report += ["", "## Read errors"]
report += [f"- {e['path']}: {e['error']}" for e in errors]
(out / "INVENTORY_REPORT.md").write_text(
    "\n".join(report) + "\n", encoding="utf-8"
)

checkpoint = {
    "stage": 1,
    "name": "Full resource inventory",
    "root": str(root),
    "files_scanned": len(records),
    "total_bytes": total_bytes,
    "duplicate_groups": len(duplicates),
    "read_errors": len(errors),
    "completed_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    "complete": len(errors) == 0,
    "next_stage": 2,
    "verification_required": True
}
(out / "STAGE01_CHECKPOINT.json").write_text(
    json.dumps(checkpoint, indent=2), encoding="utf-8"
)
(out / "READ_ERRORS.json").write_text(
    json.dumps(errors, indent=2), encoding="utf-8"
)

print(json.dumps(checkpoint, indent=2))
print("RESULTS:", out)
