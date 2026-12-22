from pathlib import Path, PurePosixPath
import struct, hashlib, json, shutil, os, sys

ROOT = Path.home() / "storage/shared/Download/Def.Jam.Fight.for.NY_PS2"
BASE = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
OUT = BASE / "extracted_big_containers"
PARTIAL = OUT / ".partial"
CHECKPOINT = BASE / "evidence/BIG_EXTRACTION_CHECKPOINT.json"
CHUNK = 1024 * 1024

def u32(data, pos, endian=">"):
    if pos < 0 or pos + 4 > len(data):
        raise ValueError(f"Чтение заголовка за границами: {pos}")
    return struct.unpack(endian + "I", data[pos:pos+4])[0]

def sha256_file(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            b = f.read(CHUNK)
            if not b:
                break
            h.update(b)
    return h.hexdigest()

def safe_name(raw):
    name = raw.decode("ascii")
    normalized = name.replace("\\", "/")
    p = PurePosixPath(normalized)
    if (not normalized or normalized.startswith("/")
        or ":" in normalized
        or any(x in ("", ".", "..") for x in normalized.split("/"))
        or p.is_absolute()):
        raise ValueError(f"Небезопасное имя ресурса: {raw!r}")
    return p

def read_records(path):
    data = path.read_bytes()
    if data[:4] not in (b"BIGF", b"BIG4"):
        return None

    count = u32(data, 8)
    pos = 24
    records = []

    for i in range(count):
        end = data.find(b"\0", pos)
        if end < 0:
            raise ValueError(f"Запись {i}: имя не завершено")

        raw_name = data[pos:end]
        name = safe_name(raw_name)

        if i == 0:
            offset, size = u32(data, 16), u32(data, 20)
        else:
            offset, size = u32(data, pos-8), u32(data, pos-4)

        finish = offset + size
        if offset < 0 or finish > len(data) or finish < offset:
            raise ValueError(
                f"Запись {i} {name}: диапазон {offset}..{finish} "
                f"за пределами файла {len(data)}"
            )

        records.append({
            "index": i, "name": str(name),
            "offset": offset, "size": size
        })
        pos = end + 9

    if len(records) != count:
        raise ValueError(f"Ожидалось {count}, разобрано {len(records)}")

    return data[:4].decode("ascii"), len(data), records

def extract_payload(source, offset, size, destination):
    h = hashlib.sha256()
    remaining = size
    with source.open("rb") as src, destination.open("xb") as dst:
        src.seek(offset)
        while remaining:
            block = src.read(min(CHUNK, remaining))
            if not block:
                raise IOError("Неожиданный конец исходного файла")
            dst.write(block)
            h.update(block)
            remaining -= len(block)
        dst.flush()
        os.fsync(dst.fileno())

    digest = h.hexdigest()
    if destination.stat().st_size != size:
        raise IOError("Размер записанного ресурса не совпал")
    if sha256_file(destination) != digest:
        raise IOError("SHA-256 записанного ресурса не совпал")
    return digest

OUT.mkdir(parents=True, exist_ok=True)
PARTIAL.mkdir(parents=True, exist_ok=True)

if CHECKPOINT.exists():
    checkpoint = json.loads(CHECKPOINT.read_text())
else:
    checkpoint = {"completed": {}, "errors": []}

containers = []
for p in sorted(ROOT.rglob("*")):
    if p.is_file():
        try:
            with p.open("rb") as f:
                if f.read(4) in (b"BIGF", b"BIG4"):
                    containers.append(p)
        except OSError:
            pass

print("Контейнеров найдено:", len(containers), flush=True)
print("Каталог результатов:", OUT, flush=True)

total_entries = 0
total_bytes = 0
total_written = 0
total_duplicate = 0
failed = []

for number, source in enumerate(containers, 1):
    rel = source.relative_to(ROOT).as_posix()
    key = rel
    stat = source.stat()
    final_dir = OUT / (rel + ".contents")
    temp_dir = PARTIAL / (rel + ".contents")

    old = checkpoint["completed"].get(key)
    if (old and old.get("source_size") == stat.st_size
        and old.get("source_mtime_ns") == stat.st_mtime_ns
        and final_dir.is_dir()):
        print(f"[{number}/{len(containers)}] Уже готов: {rel}", flush=True)
        total_entries += old["entries"]
        total_bytes += old["bytes"]
        total_written += old["written"]
        total_duplicate += old["duplicates"]
        continue

    print(f"\n[{number}/{len(containers)}] Обработка: {rel}", flush=True)

    try:
        parsed = read_records(source)
        if parsed is None:
            continue
        magic, source_size, records = parsed

        if temp_dir.exists():
            shutil.rmtree(temp_dir)
        temp_dir.mkdir(parents=True)

        seen = {}
        manifest = []
        written = 0
        duplicate_count = 0
        byte_count = 0

        with source.open("rb") as src:
            for r in records:
                name = PurePosixPath(r["name"])
                out_key = r["name"].casefold()
                destination = temp_dir.joinpath(*name.parts)

                destination.parent.mkdir(parents=True, exist_ok=True)
                byte_count += r["size"]

                if out_key in seen:
                    previous = seen[out_key]
                    h = hashlib.sha256()
                    src.seek(r["offset"])
                    remaining = r["size"]
                    while remaining:
                        block = src.read(min(CHUNK, remaining))
                        if not block:
                            raise IOError("Конец файла при проверке повтора")
                        h.update(block)
                        remaining -= len(block)
                    digest = h.hexdigest()

                    if (previous["size"] != r["size"]
                        or previous["sha256"] != digest):
                        raise ValueError(
                            f"Конфликт повторного имени: {r['name']}"
                        )

                    manifest.append({
                        **r, "sha256": digest,
                        "verified": True,
                        "duplicate_of_index": previous["index"],
                        "output": previous["output"]
                    })
                    duplicate_count += 1
                    continue

                digest = extract_payload(
                    source, r["offset"], r["size"], destination
                )
                seen[out_key] = {
                    "index": r["index"],
                    "size": r["size"],
                    "sha256": digest,
                    "output": r["name"]
                }
                manifest.append({
                    **r, "sha256": digest,
                    "verified": True, "output": r["name"]
                })
                written += r["size"]

        if len(manifest) != len(records):
            raise ValueError("Количество записей в манифесте не совпало")

        final_dir.parent.mkdir(parents=True, exist_ok=True)
        if final_dir.exists():
            raise FileExistsError(
                f"Каталог результата уже существует, но не подтверждён "
                f"контрольной точкой: {final_dir}"
            )
        temp_dir.rename(final_dir)

        checkpoint["completed"][key] = {
            "magic": magic,
            "source_size": stat.st_size,
            "source_mtime_ns": stat.st_mtime_ns,
            "entries": len(manifest),
            "bytes": byte_count,
            "written": written,
            "duplicates": duplicate_count,
            "output": str(final_dir.relative_to(OUT))
        }

        manifest_path = BASE / "evidence" / (
            "MANIFEST_" + rel.replace("/", "__") + ".json"
        )
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(json.dumps({
            "container": rel,
            "magic": magic,
            "source_size": source_size,
            "summary": {
                "entries": len(manifest),
                "bytes": byte_count,
                "written_bytes": written,
                "duplicate_entries": duplicate_count,
                "verified": sum(x["verified"] for x in manifest)
            },
            "files": manifest
        }, indent=2, ensure_ascii=False) + "\n")

        CHECKPOINT.write_text(json.dumps(
            checkpoint, indent=2, ensure_ascii=False
        ) + "\n")

        total_entries += len(manifest)
        total_bytes += byte_count
        total_written += written
        total_duplicate += duplicate_count

        print(
            f"  ГОТОВО: записей={len(manifest)}, "
            f"байт={byte_count}, физических дублей={duplicate_count}",
            flush=True
        )

    except Exception as e:
        failed.append({"container": rel, "error": str(e)})
        checkpoint["errors"].append({
            "container": rel, "error": str(e)
        })
        CHECKPOINT.write_text(json.dumps(
            checkpoint, indent=2, ensure_ascii=False
        ) + "\n")
        print("  ОШИБКА:", e, flush=True)

summary = {
    "containers_found": len(containers),
    "containers_completed": len(checkpoint["completed"]),
    "entries_processed_this_run": total_entries,
    "bytes_processed_this_run": total_bytes,
    "physical_bytes_written_this_run": total_written,
    "duplicate_entries_this_run": total_duplicate,
    "errors_this_run": failed,
    "checkpoint": str(CHECKPOINT),
    "output": str(OUT)
}

(BASE / "evidence/BIG_EXTRACTION_RUN_SUMMARY.json").write_text(
    json.dumps(summary, indent=2, ensure_ascii=False) + "\n"
)

print("\n===== ИТОГ ТЕКУЩЕГО ЗАПУСКА =====")
print(json.dumps(summary, indent=2, ensure_ascii=False))
