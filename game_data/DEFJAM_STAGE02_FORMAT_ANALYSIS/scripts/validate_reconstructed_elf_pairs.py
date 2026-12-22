import json
import struct
from pathlib import Path
from collections import Counter

BASE = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
ROOT = BASE / "extracted_big_containers"
DATA = json.loads((BASE / "evidence/DEEP_ORD_ORL_ANALYSIS.json").read_text())

def unpack(d):
    if d[:2] != b"\x10\xfb":
        raise ValueError("Not RefPack")

    expected = int.from_bytes(d[2:5], "big")
    src = 5
    out = bytearray()
    ended = False

    def literals(n):
        nonlocal src
        if src+n > len(d):
            raise ValueError("Truncated literals")
        out.extend(d[src:src+n])
        src += n
        if len(out) > expected:
            raise ValueError("Output too large")

    while src < len(d):
        c = d[src]
        src += 1

        if c < 0x80:
            if src+1 > len(d): raise ValueError("Short command")
            b = d[src]; src += 1
            nlit = c & 3
            n = ((c & 0x1c) >> 2)+3
            dist = (((c & 0x60) << 3) | b)+1
        elif c < 0xc0:
            if src+2 > len(d): raise ValueError("Medium command")
            b1,b2 = d[src:src+2]; src += 2
            nlit = (b1 >> 6)&3
            n = (c&0x3f)+4
            dist = (((b1&0x3f)<<8)|b2)+1
        elif c < 0xe0:
            if src+3 > len(d): raise ValueError("Long command")
            b1,b2,b3 = d[src:src+3]; src += 3
            nlit = c&3
            n = (((c&0x0c)<<6)|b3)+5
            dist = (((c&0x10)<<12)|(b1<<8)|b2)+1
        elif c < 0xfc:
            literals((c&0x1f)*4+4)
            continue
        else:
            literals(c&3)
            ended = True
            break

        literals(nlit)
        if dist > len(out): raise ValueError("Invalid back-reference")
        if len(out)+n > expected: raise ValueError("Output overflow")
        for _ in range(n):
            out.append(out[-dist])

    if not ended or len(out) != expected:
        raise ValueError("Incomplete or wrong-size stream")
    return bytes(out)

groups = {}
for f in DATA["file_details"]:
    if f["ext"] in (".ord", ".orl"):
        key = (str(Path(f["path"]).parent), f["stem"])
        groups.setdefault(key, {})[f["ext"]] = f["path"]

results = []
stats = Counter()
errors = []

for key,g in sorted(groups.items()):
    if ".ord" not in g or ".orl" not in g:
        continue

    try:
        a = (ROOT/g[".ord"]).read_bytes()
        b = (ROOT/g[".orl"]).read_bytes()

        # BASE00 is the previously confirmed uncompressed split ELF.
        if a.startswith(b"\x10\xfb"):
            a = unpack(a)
            b = unpack(b)

        combined = a+b

        if combined[:4] != b"\x7fELF":
            raise ValueError("Combined data does not start with ELF")

        if combined[4:7] != bytes([1,1,1]):
            raise ValueError("Not ELF32 little-endian version 1")

        hdr = struct.unpack_from("<16sHHIIIIIHHHHHH", combined, 0)
        _, etype, machine, version, entry, phoff, shoff, flags, ehsize, phentsize, phnum, shentsize, shnum, shstrndx = hdr

        if machine != 8:
            raise ValueError(f"Unexpected machine {machine}")
        if etype != 1:
            raise ValueError(f"Not relocatable ELF: type={etype}")
        if ehsize != 52 or shentsize != 40:
            raise ValueError("Unexpected ELF header/section entry size")
        if shnum == 0 or shstrndx >= shnum:
            raise ValueError("Invalid section table count/index")

        end = shoff + shnum*shentsize
        if shoff < ehsize or end > len(combined):
            raise ValueError("Section table outside reconstructed ELF")

        sections = []
        for i in range(shnum):
            off = shoff+i*shentsize
            sh = struct.unpack_from("<IIIIIIIIII", combined, off)
            name,type_,flags_,addr,offset,size,link,info,align,entsize = sh

            if type_ != 8 and size and offset+size > len(combined):
                raise ValueError(f"Section {i} outside reconstructed ELF")

            sections.append({
                "index": i, "name_offset": name, "type": type_,
                "offset": offset, "size": size,
                "link": link, "info": info, "entsize": entsize
            })

        # Verify section-name string table.
        st = sections[shstrndx]
        strings = combined[st["offset"]:st["offset"]+st["size"]]
        names = []
        for s in sections:
            p = s["name_offset"]
            if p >= len(strings):
                raise ValueError("Section name outside string table")
            q = strings.find(b"\0",p)
            if q < 0:
                raise ValueError("Unterminated section name")
            names.append(strings[p:q].decode("ascii","replace"))

        for s,n in zip(sections,names):
            s["name"] = n

        name_set = set(names)
        if not {".data",".shstrtab",".strtab",".symtab",".rel.data"}.issubset(name_set):
            raise ValueError("Expected sections missing")

        by_name = {s["name"]:s for s in sections}

        sym = by_name[".symtab"]
        rel = by_name[".rel.data"]
        if sym["entsize"] != 16 or sym["size"] % 16:
            raise ValueError("Invalid ELF32 symbol table")
        if rel["entsize"] != 8 or rel["size"] % 8:
            raise ValueError("Invalid ELF32 relocation table")

        if sym["link"] >= shnum or rel["link"] >= shnum or rel["info"] >= shnum:
            raise ValueError("Invalid symbol/relocation section links")

        stats["valid_reconstructed_elf"] += 1
        stats["total_sections"] += shnum
        stats["total_symbols"] += sym["size"]//16
        stats["total_relocations"] += rel["size"]//8

        results.append({
            "path":key[0], "stem":key[1],
            "combined_size":len(combined),
            "elf_type":etype, "machine":machine,
            "section_count":shnum,
            "section_names":names,
            "symbol_count":sym["size"]//16,
            "relocation_count":rel["size"]//8,
            "data_size":by_name[".data"]["size"],
            "rel_data_size":rel["size"]
        })

    except Exception as e:
        stats["failed"] += 1
        errors.append({"path":key[0],"stem":key[1],"error":str(e)})

print("===== RECONSTRUCTED ELF VALIDATION =====")
print("Pairs checked:", len(results)+len(errors))
print("Valid ELF:", stats["valid_reconstructed_elf"])
print("Failed:", stats["failed"])
print("Total sections:", stats["total_sections"])
print("Total symbols:", stats["total_symbols"])
print("Total relocations:", stats["total_relocations"])

print("\n===== FIRST 15 VALID OBJECTS =====")
for r in results[:15]:
    print(r["path"], r["stem"],
          "size:",r["combined_size"],
          "sections:",r["section_names"],
          "symbols:",r["symbol_count"],
          "relocations:",r["relocation_count"])

print("\n===== ERRORS =====")
for e in errors[:30]:
    print(e)

report = {
    "pairs_checked":len(results)+len(errors),
    "statistics":dict(stats),
    "valid_objects":results,
    "errors":errors,
    "all_passed":len(errors)==0 and len(results)==306
}
dest = BASE/"evidence/RECONSTRUCTED_ELF_PAIR_VALIDATION.json"
dest.write_text(json.dumps(report,indent=2),encoding="utf-8")
print("\nJSON:",dest)
