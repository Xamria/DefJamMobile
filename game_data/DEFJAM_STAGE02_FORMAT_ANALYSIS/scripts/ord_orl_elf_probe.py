import json, struct
from pathlib import Path

BASE = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
ROOT = BASE / "extracted_big_containers"
DATA = json.loads((BASE / "evidence/DEEP_ORD_ORL_ANALYSIS.json").read_text())

def inspect(path):
    b = path.read_bytes()
    print("\nFILE:", path.relative_to(ROOT))
    print("SIZE:", len(b))
    print("FIRST 96:", b[:96].hex(" "))
    for magic in (b"\x7fELF", b"ELF", b".data", b".shstrtab",
                  b".strtab", b".symtab", b".rel"):
        positions = []
        start = 0
        while True:
            i = b.find(magic, start)
            if i < 0:
                break
            positions.append(i)
            start = i + 1
            if len(positions) >= 20:
                break
        if positions:
            print("MARKER", magic, positions)

    for off in range(len(b)):
        if b[off:off+4] == b"\x7fELF":
            print("ELF CANDIDATE OFFSET:", hex(off))
            if off + 52 <= len(b):
                h = b[off:off+52]
                cls, enc, ver = h[4], h[5], h[6]
                print("  ident class/data/version:", cls, enc, ver)
                if cls == 1 and enc == 1:
                    vals = struct.unpack_from("<HHIIIIIHHHHHH", h, 16)
                    names = ("type","machine","version","entry",
                             "phoff","shoff","flags","ehsize",
                             "phentsize","phnum","shentsize",
                             "shnum","shstrndx")
                    print("  ELF32 LE:", dict(zip(names, vals)))
                    _, machine, _, _, phoff, shoff, _, ehsize, phentsize, phnum, shentsize, shnum, shstrndx = vals
                    print("  machine:", machine,
                          "section_table_inside:",
                          shoff + shentsize * shnum <= len(b)-off)
                    print("  program_table_inside:",
                          phoff + phentsize * phnum <= len(b)-off)
                else:
                    print("  Not ELF32 little-endian")
            else:
                print("  Header truncated")

for ext in (".ord", ".orl"):
    group = [x for x in DATA["file_details"] if x["ext"] == ext]
    group.sort(key=lambda x: x["size"])
    chosen = [group[0], group[len(group)//2], group[-1]]
    print("\n==========", ext, "==========")
    for item in chosen:
        inspect(ROOT / item["path"])
