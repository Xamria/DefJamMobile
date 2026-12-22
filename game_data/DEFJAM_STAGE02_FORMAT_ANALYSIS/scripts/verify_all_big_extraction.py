from pathlib import Path
import json, hashlib

base = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
out = base / "extracted_big_containers"
checkpoint = json.loads(
    (base / "evidence/BIG_EXTRACTION_CHECKPOINT.json").read_text()
)

checked_containers = 0
checked_entries = 0
checked_files = 0
checked_bytes = 0
missing = []
size_errors = []
hash_errors = []
manifest_errors = []
duplicate_entries = 0

def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

for rel, info in sorted(checkpoint["completed"].items()):
    manifest_path = base / "evidence" / (
        "MANIFEST_" + rel.replace("/", "__") + ".json"
    )

    if not manifest_path.is_file():
        manifest_errors.append(f"Нет манифеста: {rel}")
        continue

    try:
        manifest = json.loads(manifest_path.read_text())
    except Exception as e:
        manifest_errors.append(f"Ошибка JSON {rel}: {e}")
        continue

    files = manifest.get("files", [])
    summary = manifest.get("summary", {})
    checked_containers += 1

    if len(files) != info["entries"]:
        manifest_errors.append(
            f"{rel}: checkpoint={info['entries']}, manifest={len(files)}"
        )

    for item in files:
        checked_entries += 1

        if not item.get("verified"):
            manifest_errors.append(
                f"Запись не отмечена verified: {rel}::{item.get('name')}"
            )

        if "duplicate_of_index" in item:
            duplicate_entries += 1
            continue

        relative = item.get("output")
        if not relative:
            manifest_errors.append(
                f"Нет output: {rel}::{item.get('name')}"
            )
            continue

        path = out / (rel + ".contents") / relative

        if not path.is_file():
            missing.append(str(path))
            continue

        checked_files += 1
        expected_size = item["size"]
        actual_size = path.stat().st_size

        if actual_size != expected_size:
            size_errors.append({
                "file": str(path),
                "expected": expected_size,
                "actual": actual_size
            })
            continue

        actual_hash = sha256(path)
        if actual_hash != item["sha256"]:
            hash_errors.append(str(path))
            continue

        checked_bytes += actual_size

result = {
    "checkpoint_containers": len(checkpoint["completed"]),
    "manifests_checked": checked_containers,
    "entries_checked": checked_entries,
    "physical_files_checked": checked_files,
    "duplicate_entries": duplicate_entries,
    "verified_bytes": checked_bytes,
    "missing_files": missing,
    "size_errors": size_errors,
    "hash_errors": hash_errors,
    "manifest_errors": manifest_errors,
    "all_checks_passed": (
        checked_containers == 89
        and checked_entries == 32294
        and not missing
        and not size_errors
        and not hash_errors
        and not manifest_errors
    )
}

target = base / "evidence/BIG_EXTRACTION_INDEPENDENT_AUDIT.json"
target.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")

print("===== НЕЗАВИСИМЫЙ АУДИТ =====")
for key, value in result.items():
    if key not in ("missing_files", "size_errors", "hash_errors", "manifest_errors"):
        print(f"{key}: {value}")

print("Первые ошибки:")
for key in ("missing_files", "size_errors", "hash_errors", "manifest_errors"):
    if result[key]:
        print(key, result[key][:5])

print("Отчёт:", target)
