from pathlib import Path
import struct, hashlib, json

root = Path.home() / "storage/shared/Download/Def.Jam.Fight.for.NY_PS2"
out = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS/samples/BIG_EXTRACTION_TEST"

targets = [
    "ASSETS/V2IP.VIV",
    "MOTION/WRES_ALL.VIV",
    "ASSETS/EISC.VIV"
]

manifest = []
errors = []
total = 0

def u32(d, p):
    return struct.unpack(">I", d[p:p+4])[0]

for rel in targets:
    source = root / rel
    d = source.read_bytes()
    count = u32(d, 8)
    pos = 24

    for i in range(count):
        end = d.find(b"\0", pos)
        if end < 0:
            errors.append(f"{rel}: имя {i} не завершено")
            break

        name = d[pos:end].decode("ascii", "replace")
        if i == 0:
            offset, size = u32(d, 16), u32(d, 20)
        else:
            offset, size = u32(d, pos-8), u32(d, pos-4)

        finish = offset + size
        if finish > len(d):
            errors.append(f"{rel}: {name}: выход за границы")
            break

        # Защита от абсолютных путей и обхода каталога.
        safe = Path(name.replace("\\", "/"))
        if safe.is_absolute() or ".." in safe.parts:
            errors.append(f"{rel}: небезопасное имя {name}")
            pos = end + 9
            continue

        dest = out / (Path(rel).as_posix() + ".contents") / safe
        dest.parent.mkdir(parents=True, exist_ok=True)

        if dest.exists():
            errors.append(f"Повторный путь: {dest}")
            pos = end + 9
            continue

        payload = d[offset:finish]
        dest.write_bytes(payload)

        digest = hashlib.sha256(payload).hexdigest()
        check = hashlib.sha256(dest.read_bytes()).hexdigest()

        ok = len(payload) == size and digest == check
        if not ok:
            errors.append(f"Проверка не пройдена: {rel}::{name}")

        manifest.append({
            "container": rel,
            "name": name,
            "size": size,
            "sha256": digest,
            "verified": ok,
            "output": str(dest.relative_to(out))
        })
        total += size
        pos = end + 9

report = {
    "containers": targets,
    "extracted": len(manifest),
    "bytes": total,
    "verified": sum(x["verified"] for x in manifest),
    "errors": errors,
    "complete": not errors and all(x["verified"] for x in manifest)
}

(out / "EXTRACTION_MANIFEST.json").write_text(
    json.dumps({"summary": report, "files": manifest},
               indent=2, ensure_ascii=False) + "\n"
)

print("=== КОНТРОЛЬНОЕ ИЗВЛЕЧЕНИЕ ===")
for k, v in report.items():
    print(f"{k}: {v}")
print("Манифест:", out / "EXTRACTION_MANIFEST.json")
