import ast, json, hashlib, re, sys, time
from pathlib import Path
from collections import Counter
from xml.etree import ElementTree as ET

BASE = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
ROOT = BASE / "extracted_big_containers"
OUT = BASE / "extracted_refpack_xml"
REPORT = BASE / "reports/deep_pass_04"
SCRIPT = BASE / "scripts/test_refpack_ord_orl.py"

REPORT.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)

tree = ast.parse(SCRIPT.read_text())
node = next(n for n in tree.body
            if isinstance(n, ast.FunctionDef) and n.name == "decode_refpack")
ns = {}
exec(compile(ast.Module(body=[node], type_ignores=[]), str(SCRIPT), "exec"), ns)
decode = ns["decode_refpack"]

files = sorted(p for p in ROOT.rglob("*")
               if p.is_file() and p.suffix.lower() == ".xml")

records = []
roots = Counter()
tags = Counter()
errors = Counter()
decoded_count = 0
xml_like = 0
valid_xml = 0
total_in = 0
total_out = 0
start = time.time()

for i, p in enumerate(files, 1):
    rel = p.relative_to(ROOT)
    rec = {"path": str(rel), "status": None}

    try:
        raw = p.read_bytes()
        total_in += len(raw)

        if not raw.startswith(b"\x10\xfb"):
            rec["status"] = "NOT_REFPACK"
            records.append(rec)
            continue

        data, consumed, trailing = decode(raw)
        decoded_count += 1
        total_out += len(data)

        rec.update({
            "status": "DECODED",
            "input_size": len(raw),
            "output_size": len(data),
            "consumed": consumed,
            "trailing": trailing,
            "sha256": hashlib.sha256(data).hexdigest()
        })

        dest = (OUT / rel).resolve()
        if OUT.resolve() not in dest.parents:
            raise ValueError("Unsafe output path")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)

        stripped = data.lstrip(b"\xef\xbb\xbf \t\r\n")
        if stripped.startswith(b"<"):
            xml_like += 1

        # Извлекаем теги без изменения исходного содержимого.
        text = data.decode("latin-1", "replace")
        found = re.findall(r"<([A-Za-z_][A-Za-z0-9_.:-]*)\b", text)
        tags.update(found)

        # Первый реальный тег, пропуская <? и <! конструкции.
        first = re.search(r"<([A-Za-z_][A-Za-z0-9_.:-]*)\b", text)
        if first:
            roots[first.group(1)] += 1
            rec["first_tag"] = first.group(1)

        try:
            element = ET.fromstring(data)
            valid_xml += 1
            rec["xml_parse"] = "VALID"
            rec["xml_root"] = element.tag
        except Exception as e:
            rec["xml_parse"] = "NONSTANDARD_OR_INVALID"
            rec["xml_error"] = str(e)[:180]

    except Exception as e:
        rec["status"] = "ERROR"
        rec["error"] = str(e)[:250]
        errors[type(e).__name__] += 1

    records.append(rec)

    if i % 100 == 0:
        print(f"Processed {i}/{len(files)}")

summary = {
    "files_found": len(files),
    "refpack_decoded": decoded_count,
    "xml_like_outputs": xml_like,
    "valid_standard_xml": valid_xml,
    "errors": sum(errors.values()),
    "error_types": dict(errors),
    "input_bytes": total_in,
    "decompressed_bytes": total_out,
    "elapsed_seconds": round(time.time() - start, 2),
    "top_root_tags": roots.most_common(80),
    "top_tags": tags.most_common(150)
}

(REPORT / "DEEP_PASS_04_XML_SUMMARY.json").write_text(
    json.dumps(summary, indent=2, ensure_ascii=False)
)
(REPORT / "DEEP_PASS_04_XML_MANIFEST.json").write_text(
    json.dumps(records, indent=2, ensure_ascii=False)
)

with (REPORT / "DEEP_PASS_04_TAGS.csv").open("w") as f:
    f.write("tag,count\n")
    for tag, count in tags.most_common():
        f.write(f'"{tag}",{count}\n')

print("\n===== DEEP PASS 04 XML SUMMARY =====")
print(json.dumps(summary, indent=2, ensure_ascii=False))
print("\nOutput:", OUT)
print("Reports:", REPORT)
