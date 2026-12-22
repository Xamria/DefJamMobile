import json
import struct
import tempfile
import unittest
from pathlib import Path

from tools.ea_model_inspect import ModelFormatError, inspect_model, parse_elf_object
from tools.resource_import import read_archive_index


def _literal_refpack(data: bytes) -> bytes:
    output = bytearray(b"\x10\xfb" + len(data).to_bytes(3, "big"))
    position = 0
    while len(data) - position >= 4:
        count = min(112, ((len(data) - position) // 4) * 4)
        output.append(0xE0 + (count - 4) // 4)
        output.extend(data[position:position + count])
        position += count
    tail = len(data) - position
    output.append(0xFC | tail)
    output.extend(data[position:])
    return bytes(output)


def _make_elf() -> bytes:
    data = bytes(range(16))
    shstr = b"\0.data\0.shstrtab\0.strtab\0.symtab\0.rel.data\0"
    section_names = {"data": 1, "shstr": 7, "strtab": 17, "symtab": 25, "rel": 33}
    names = [
        "__Bone:::root.root",
        "__Skeleton:::root",
        "__Model:::sample",
        "__BBOX:::sample",
        "__EAGL::TAR:::RUNTIME_ALLOC::SHAPENAME=sample",
        "__EAGL::GeoPrimState:::sample",
    ]
    strtab = bytearray(b"\0")
    name_offsets = {}
    for name in names:
        name_offsets[name] = len(strtab)
        strtab.extend(name.encode() + b"\0")

    symbols = bytearray(16)
    for index, name in enumerate(names, start=1):
        symbols.extend(struct.pack(
            "<IIIBBH", name_offsets[name], index * 4, 4, 17, 0, 1
        ))
    reloc = struct.pack("<II", 4, (1 << 8) | 2)

    image = bytearray(52)
    image[:7] = b"\x7fELF\x01\x01\x01"
    sections_data = [
        ("data", data, 1, 3, 4, 0, 0),
        ("shstr", shstr, 3, 0, 1, 0, 0),
        ("strtab", bytes(strtab), 3, 0, 1, 0, 0),
        ("symtab", bytes(symbols), 2, 0, 4, 3, 1),
        ("rel", reloc, 9, 0, 4, 4, 1),
    ]
    section_records = [{"name": 0, "type": 0, "offset": 0, "size": 0,
                        "flags": 0, "link": 0, "info": 0, "align": 0, "entsize": 0}]
    for _, payload, *_ in sections_data:
        while len(image) % 4:
            image.append(0)
        offset = len(image)
        image.extend(payload)
        section_records.append(None)
        section_records[-1] = {"offset": offset, "size": len(payload)}

    while len(image) % 4:
        image.append(0)
    shoff = len(image)
    image.extend(bytes(40))  # null section header
    for index, (key, payload, kind, flags, align, link, info) in enumerate(sections_data, start=1):
        record = section_records[index]
        name_key = {"data": "data", "shstr": "shstr", "strtab": "strtab",
                    "symtab": "symtab", "rel": "rel"}[key]
        name_offset = section_names[name_key]
        entry_size = 16 if key == "symtab" else (8 if key == "rel" else 0)
        image.extend(struct.pack(
            "<IIIIIIIIII", name_offset, kind, flags, 0,
            record["offset"], record["size"], link, info, align, entry_size
        ))

    struct.pack_into("<HHIIIII", image, 16, 1, 8, 1, 0, 0, shoff, 0)
    struct.pack_into("<HHHHHH", image, 40, 52, 0, 0, 40, 6, 2)
    return bytes(image)


class EAModelInspectTests(unittest.TestCase):
    def test_parses_eagl_skeleton_model_and_material_symbols(self):
        parsed = parse_elf_object(_make_elf())
        summary = parsed["summary"]
        self.assertEqual(summary["bone_count"], 1)
        self.assertEqual(summary["skeleton_count"], 1)
        self.assertEqual(summary["model_count"], 1)
        self.assertEqual(summary["bbox_count"], 1)
        self.assertEqual(summary["texture_shape_count"], 1)
        self.assertEqual(summary["primitive_state_count"], 1)
        self.assertEqual(summary["relocation_count"], 1)
        self.assertEqual(parsed["data_section"], bytes(range(16)))

    def test_inspects_refpack_wrapped_object_and_writes_manifest(self):
        elf = _make_elf()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "sample.o"
            source.write_bytes(_literal_refpack(elf))
            output = root / "out"
            manifest = inspect_model(source, output)
            saved = json.loads((output / "ea_model_manifest.json").read_text())
            self.assertEqual(manifest["summary"]["bone_count"], 1)
            self.assertEqual(saved["summary"]["model_count"], 1)
            self.assertEqual((output / "model.elf").read_bytes(), elf)
            self.assertEqual((output / "model_data.bin").read_bytes(), bytes(range(16)))

    def test_inspects_real_v2cm_character_model_when_assets_are_available(self):
        repository_root = Path(__file__).resolve().parents[1]
        archive = (
            repository_root
            / "game_data/Def.Jam.Fight.for.NY_PS2/ASSETS/V2CM.VIV"
        )
        if not archive.is_file():
            self.skipTest("V2CM.VIV is not included in this checkout")
        _, entries = read_archive_index(archive)
        entry = next(item for item in entries if item.name == "V2CM_B1_01A.o")
        with archive.open("rb") as stream:
            stream.seek(entry.offset)
            compressed = stream.read(entry.size)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "V2CM_B1_01A.o"
            source.write_bytes(compressed)
            manifest = inspect_model(source, root / "model")
            summary = manifest["summary"]
            self.assertGreater(summary["bone_count"], 0)
            self.assertEqual(summary["skeleton_count"], 1)
            self.assertEqual(summary["model_count"], 1)
            self.assertGreater(summary["texture_shape_count"], 0)
            self.assertGreater(summary["microcode_count"], 0)

    def test_rejects_non_mips_object(self):
        elf = bytearray(_make_elf())
        struct.pack_into("<H", elf, 18, 3)
        with self.assertRaises(ModelFormatError):
            parse_elf_object(bytes(elf))

    def test_refuses_to_overwrite_existing_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "sample.o"
            source.write_bytes(_literal_refpack(_make_elf()))
            output = root / "out"
            output.mkdir()
            with self.assertRaises(FileExistsError):
                inspect_model(source, output)


if __name__ == "__main__":
    unittest.main()
