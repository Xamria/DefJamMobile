import struct, json
from pathlib import Path

BASE = Path.home() / "storage/shared/Download/DEFJAM_STAGE02_FORMAT_ANALYSIS"
ROOT = BASE / "extracted_big_containers"
DATA = json.loads((BASE / "evidence/DEEP_ORD_ORL_ANALYSIS.json").read_text())

pairs = {}
for f in DATA["file_details"]:
    if f["ext"] in (".ord", ".orl"):
        key = (str(Path(f["path"]).parent), f["stem"])
        pairs.setdefault(key, {})[f["ext"]] = f["path"]

def test(key, pair):
    a = (ROOT / pair[".ord"]).read_bytes()
    b = (ROOT / pair[".orl"]).read_bytes()
    combined = a + b

    print("\nPAIR:", key)
    print("ORD:", len(a), "ORL:", len(b), "COMBINED:", len(combined))

    if a[:4] != b"\x7fELF":
        print("ORD does not start with ELF; skip standard ELF test")
        return

    if len(a) < 52:
        print("Truncated ELF header")
        return

    h = struct.unpack_from("<HHIIIIIHHHHHH", a, 16)
    names = ("type","machine","version","entry","phoff","shoff",
             "flags","ehsize","phentsize","phnum","shentsize",
             "shnum","shstrndx")
    v = dict(zip(names, h))
    print("HEADER:", v)

    shoff = v["shoff"]
    shentsize = v["shentsize"]
    shnum = v["shnum"]
    shstrndx = v["shstrndx"]

    end = shoff + shentsize * shnum
    print("SECTION TABLE:", hex(shoff), "to", hex(end))
    print("INSIDE ORD:", end <= len(a))
    print("INSIDE COMBINED:", end <= len(combined))

    if shentsize != 40 or shnum == 0 or end > len(combined):
        print("Section table cannot be parsed safely")
        return

    sections = []
    for i in range(shnum):
        off = shoff + i * shentsize
        sh = struct.unpack_from("<IIIIIIIIII", combined, off)
        sections.append(sh)

    if not (0 <= shstrndx < len(sections)):
        print("Invalid section-name table index")
        return

    strsec = sections[shstrndx]
    str_off, str_size = strsec[4], strsec[5]
    print("SHSTRTAB:", hex(str_off), str_size,
          "inside combined:", str_off + str_size <= len(combined))

    if str_off + str_size > len(combined):
        print("Section name string table outside combined data")
        return

    strings = combined[str_off:str_off+str_size]

    def get_name(idx):
        if idx >= len(strings):
            return "<BAD_NAME_OFFSET>"
        end = strings.find(b"\0", idx)
        if end < 0:
            end = len(strings)
        return strings[idx:end].decode("ascii", "replace")

    valid = 0
    print("SECTIONS:")
    for i, sh in enumerate(sections):
        name, typ, flags, addr, off, size, link, info, align, entsize = sh
        inside = off + size <= len(combined) or size == 0
        if inside:
            valid += 1
        print({
            "index": i, "name": get_name(name), "type": typ,
            "offset": hex(off), "size": size,
            "link": link, "info": info,
            "align": align, "entsize": entsize,
            "inside_combined": inside
        })

    print("VALID_SECTION_RANGES:", valid, "/", len(sections))
    print("RESULT:", "PASS" if valid == len(sections) else "PARTIAL")

for key, pair in pairs.items():
    if ".ord" in pair and ".orl" in pair:
        if key[1].lower() == "base00":
            test(key, pair)

