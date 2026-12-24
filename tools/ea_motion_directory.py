"""Read candidate animation-bank directory tables using ELF relocations."""
import struct


def bank_directory(data, symbols, relocations):
    """Expose pointer-linked entries; channel semantics are not yet decoded."""
    reloc = {r["offset"] for r in relocations if r["section"] == ".rel.data" and r["type"] == 2}
    def word(at):
        if at < 0 or at + 4 > len(data):
            raise ValueError("out of bounds")
        return struct.unpack_from("<I", data, at)[0]
    def pointer(at):
        if at not in reloc:
            raise ValueError("missing relocation")
        p = word(at)
        if p >= len(data):
            raise ValueError("pointer outside data")
        return p
    result = []
    for sym in symbols:
        if not sym["name"].startswith("__AnimationBank:::"):
            continue
        at = sym["value"]
        try:
            header = [word(at+i*4) for i in range(4)]
            count = header[1]
            if not 0 < count <= len(data)//4:
                raise ValueError("invalid entry count")
            entries, names = pointer(at+16), pointer(at+20)
            if entries+4*count > len(data) or names+4*count > len(data):
                raise ValueError("table outside data")
            records = []
            for i in range(count):
                entry, name = pointer(entries+4*i), pointer(names+4*i)
                end = data.find(b"\0", name, min(len(data), name+128))
                if end < 0:
                    raise ValueError("unterminated name")
                label = data[name:end].decode("ascii")
                if entry + 20 > len(data):
                    raise ValueError("entry descriptor outside data")
                descriptor = [word(entry + j*4) for j in range(5)]
                references = [{"word_index": j, "target_offset": pointer(entry+j*4)}
                              for j in range(5) if entry+j*4 in reloc]
                records.append({"name": label, "data_offset": entry, "name_offset": name,
                                "descriptor_words": descriptor, "descriptor_references": references})
            result.append({"symbol": sym["name"], "status": "relocation_backed_directory",
                           "header_words": header, "entries": records})
        except (ValueError, UnicodeDecodeError) as exc:
            result.append({"symbol": sym["name"], "status": "unverified", "reason": str(exc)})
    return result
