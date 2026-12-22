import json
import struct
import tempfile
import zlib
import unittest
from pathlib import Path

from tools.ea_texture_extract import (
    extract_type2_textures,
    extract_texture_tree,
    unswizzle_ps2_palette_rgba8888,
    scale_ps2_alpha_rgba8888,
)

from tools.shps_extract import (
    ShpsFormatError,
    decode_refpack,
    extract_shps,
    parse_shps_directory,
    parse_ea_old_shape_entry,
    parse_shps_entries,
)


def make_shps() -> bytes:
    # Two PL records; the first models the validated EAGL trailer at +0x420.
    data = bytearray(48 + 1408 + 1408)
    data[:4] = b"SHPS"
    data[12:16] = b"G359"
    struct.pack_into("<II", data, 4, len(data), 3)
    data[16:20] = b"0000"
    struct.pack_into("<I", data, 20, 40)
    data[24:28] = b"pl01"
    struct.pack_into("<I", data, 28, 48)
    data[32:36] = b"pl02"
    struct.pack_into("<I", data, 36, 1456)
    data[40:48] = b"META0000"
    data[48:56] = b"ABCDWXYZ"
    data[48 + 1056:48 + 1060] = b"EAGL"
    data[1456:1456 + 4] = b"WXYZ"
    return bytes(data)


def literal_refpack(data: bytes) -> bytes:
    if len(data) % 4:
        raise ValueError("test helper expects a multiple of four bytes")
    commands = bytearray()
    for offset in range(0, len(data), 4):
        commands.extend(b"\xe0")
        commands.extend(data[offset:offset + 4])
    commands.append(0xfc)  # terminal command with zero trailing literals
    return b"\x10\xfb" + len(data).to_bytes(3, "big") + bytes(commands)


class ShpsDecoderTests(unittest.TestCase):
    def test_decodes_literal_refpack(self):
        raw = literal_refpack(b"SHPS")
        decoded, consumed, trailing = decode_refpack(raw)
        self.assertEqual(decoded, b"SHPS")
        self.assertEqual(consumed, len(raw))
        self.assertEqual(trailing, 0)

    def test_parses_pl_directory_and_offsets(self):
        data = make_shps()
        blocks = parse_shps_directory(data)
        self.assertEqual(
            [(b["name"], b["offset"], b["end"], b["size"]) for b in blocks],
            [("pl01", 48, 1456, 1408), ("pl02", 1456, 2864, 1408)],
        )

    def test_rejects_directory_out_of_bounds(self):
        data = bytearray(make_shps())
        struct.pack_into("<I", data, 8, 100)
        with self.assertRaises(ShpsFormatError):
            parse_shps_directory(bytes(data))

    def test_rejects_wrong_g359_directory_id(self):
        data = bytearray(make_shps())
        data[12:16] = b"NOPE"
        with self.assertRaises(ShpsFormatError):
            parse_shps_directory(bytes(data))

    def test_rejects_block_pointing_into_directory(self):
        data = bytearray(make_shps())
        struct.pack_into("<I", data, 28, 32)
        with self.assertRaises(ShpsFormatError):
            parse_shps_directory(bytes(data))

    def test_extracts_raw_blocks_and_manifest_without_changing_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "sample.ssh"
            original = literal_refpack(make_shps())
            source.write_bytes(original)
            output = root / "out"

            manifest = extract_shps(source, output)

            self.assertEqual(source.read_bytes(), original)
            self.assertEqual((output / "sample.shps").read_bytes(), make_shps())
            self.assertEqual((output / "sample_pl" / "pl01.bin").read_bytes(), make_shps()[48:1456])
            pre_eagl = output / "sample_pl" / "pl01.pre_eagl.bin"
            self.assertEqual(pre_eagl.read_bytes(), make_shps()[48:48 + 1056])
            self.assertEqual(manifest["pl_blocks"][0]["pre_eagl_region"]["size"], 1056)
            eagl = output / "sample_pl" / "pl01.eagl.bin"
            self.assertEqual(eagl.read_bytes(), b"EAGL" + bytes(1408 - 1060))
            self.assertEqual(manifest["pl_blocks"][0]["eagl"]["offset_in_pl"], 1056)
            self.assertEqual((output / "sample_pl" / "pl02.bin").read_bytes(), b"WXYZ" + bytes(1404))
            self.assertEqual(manifest["shps"]["pl_block_count"], 2)
            self.assertTrue((output / "shps_extract_manifest.json").is_file())

    def test_parses_ea_palette_entry_header(self):
        entry = bytearray(1056)
        entry[0] = 0x21  # EA old-shape palette entry type 33
        entry[1:4] = (0x410).to_bytes(3, "little")
        struct.pack_into("<HH", entry, 4, 256, 1)
        entry[16:1040] = bytes(range(256)) * 4
        entry[1040:1056] = b"TRAILING-16-BYTE"

        parsed = parse_ea_old_shape_entry(bytes(entry))

        self.assertEqual(parsed["entry_type"], 0x21)
        self.assertEqual(parsed["declared_block_size"], 0x410)
        self.assertEqual((parsed["width"], parsed["height"]), (256, 1))
        self.assertEqual(parsed["data_size"], 1024)
        self.assertEqual(parsed["trailing_size"], 16)
        self.assertTrue(parsed["is_palette_entry"])

    def test_rejects_unbounded_ea_entry_header(self):
        entry = bytearray(32)
        entry[0] = 0x21
        entry[1:4] = (0x1000).to_bytes(3, "little")
        self.assertIsNone(parse_ea_old_shape_entry(bytes(entry)))

    def test_extracts_palette_data_from_pre_eagl_ea_entry(self):
        decoded = bytearray(24 + 8 + 1408)
        decoded[:4] = b"SHPS"
        decoded[12:16] = b"G359"
        struct.pack_into("<II", decoded, 4, len(decoded), 1)
        decoded[16:20] = b"pl01"
        struct.pack_into("<I", decoded, 20, 32)
        block = memoryview(decoded)[32:32 + 1408]
        block[0] = 0x21
        block[1:4] = (0x410).to_bytes(3, "little")
        struct.pack_into("<HH", block, 4, 256, 1)
        block[16:1040] = bytes(range(256)) * 4
        block[1056:1060] = b"EAGL"

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "palette.ssh"
            source.write_bytes(literal_refpack(bytes(decoded)))
            manifest = extract_shps(source, root / "out")
            palette = root / "out" / "palette_pl" / "pl01.palette.bin"
            self.assertEqual(palette.stat().st_size, 1024)
            record = manifest["pl_blocks"][0]
            self.assertEqual(record["ea_entry"]["entry_type"], 0x21)
            self.assertEqual(record["palette_data"]["size"], 1024)
            self.assertEqual(record["ea_entry"]["trailing_size"], 16)

    def test_parses_full_directory_including_non_pl_entry(self):
        entries = parse_shps_entries(make_shps())
        self.assertEqual([entry["name"] for entry in entries], ["0000", "pl01", "pl02"])
        self.assertEqual(entries[0]["offset"], 40)

    def test_unswizzles_256_color_ps2_rgba_palette(self):
        palette = bytearray()
        for index in range(256):
            palette.extend((index, index, index, 255))
        converted = unswizzle_ps2_palette_rgba8888(bytes(palette))
        self.assertEqual(converted[8 * 4:9 * 4], bytes(palette[16 * 4:17 * 4]))
        self.assertEqual(converted[16 * 4:17 * 4], bytes(palette[8 * 4:9 * 4]))

    def test_scales_ps2_alpha_to_png_range(self):
        rgba = bytes((1, 2, 3, 0, 4, 5, 6, 64, 7, 8, 9, 128, 10, 11, 12, 200))
        converted = scale_ps2_alpha_rgba8888(rgba)
        self.assertEqual(
            [converted[index] for index in (3, 7, 11, 15)],
            [0, 127, 255, 255],
        )

    def test_extracts_type2_indexed_image_to_png(self):
        decoded = bytearray(32 + 32 + 1040)
        decoded[:4] = b"SHPS"
        decoded[12:16] = b"G359"
        struct.pack_into("<II", decoded, 4, len(decoded), 1)
        decoded[16:20] = b"0000"
        struct.pack_into("<I", decoded, 20, 32)
        block = memoryview(decoded)[32:]
        block[0] = 2
        block[1:4] = (32).to_bytes(3, "little")
        struct.pack_into("<HH", block, 4, 2, 2)
        block[16:24] = bytes((0, 1, 0, 0, 2, 3, 0, 0))
        block[24:32] = bytes(8)  # trailing 16-byte block alignment
        palette_header = 32
        block[palette_header] = 0x21
        block[palette_header + 1:palette_header + 4] = (0x410).to_bytes(3, "little")
        struct.pack_into("<HH", block, palette_header + 4, 256, 1)
        palette = bytearray(1024)
        palette[0:4] = bytes((255, 0, 0, 255))
        palette[4:8] = bytes((0, 255, 0, 255))
        palette[8:12] = bytes((0, 0, 255, 255))
        palette[12:16] = bytes((255, 255, 255, 255))
        block[palette_header + 16:palette_header + 1040] = palette

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "sample.shps"
            source.write_bytes(bytes(decoded))
            output = root / "textures"
            manifest = extract_type2_textures(source, output)
            png = output / "0000_00.png"
            content = png.read_bytes()
            self.assertEqual(content[:8], b"\x89PNG\r\n\x1a\n")
            self.assertEqual(struct.unpack(">II", content[16:24]), (2, 2))
            cursor = 8
            compressed = bytearray()
            while cursor < len(content):
                size = struct.unpack_from(">I", content, cursor)[0]
                kind = content[cursor + 4:cursor + 8]
                chunk = content[cursor + 8:cursor + 8 + size]
                if kind == b"IDAT":
                    compressed.extend(chunk)
                cursor += size + 12
            rows = zlib.decompress(bytes(compressed))
            self.assertEqual(
                rows,
                b"\x00" + bytes((255, 0, 0, 255, 0, 255, 0, 255))
                + b"\x00" + bytes((0, 0, 255, 255, 255, 255, 255, 255)),
            )
            self.assertEqual(manifest["textures_extracted"], 1)
            self.assertEqual(manifest["textures"][0]["width"], 2)

    def test_extracts_real_repository_texture_sample(self):
        repository_root = Path(__file__).resolve().parents[1]
        sample = (
            repository_root
            / "game_data/DEFJAM_STAGE02_FORMAT_ANALYSIS/reports/deep_pass_100/decoded/"
            / "V2CP_551_0001_A01_01.SHPS.decoded"
        )
        if not sample.is_file():
            self.skipTest("Stage 02 decoded sample is not present in this checkout")
        with tempfile.TemporaryDirectory() as tmp:
            manifest = extract_type2_textures(sample, Path(tmp))
            self.assertGreaterEqual(manifest["textures_extracted"], 1)
            texture = next(
                item for item in manifest["textures"]
                if item["directory_name"] == "0000"
            )
            self.assertEqual((texture["width"], texture["height"]), (108, 28))
            self.assertEqual(texture["image_data_size"], 3024)
            self.assertEqual(texture["row_stride"], 108)
            self.assertEqual(texture["trailing_alignment_size"], 0)
            self.assertEqual(texture["palette"]["size"], 1024)
            self.assertTrue(texture["palette"]["swizzled"])
            self.assertEqual(
                texture["palette"]["alpha_conversion"],
                "PS2 0..128 to PNG 0..255",
            )

    def test_extracts_all_stage100_texture_samples(self):
        repository_root = Path(__file__).resolve().parents[1]
        sample_dir = (
            repository_root
            / "game_data/DEFJAM_STAGE02_FORMAT_ANALYSIS/reports/deep_pass_100/decoded"
        )
        if not list(sample_dir.glob("*.SHPS.decoded")):
            self.skipTest("Stage 02 decoded samples are not present in this checkout")
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "textures"
            summary = extract_texture_tree(sample_dir, output)
            self.assertEqual(summary["files_seen"], 23)
            self.assertEqual(summary["files_with_textures"], 23)
            self.assertEqual(summary["textures_extracted"], 23)
            self.assertEqual(summary["errors"], [])
            batch_manifest_path = output / "ea_texture_batch_manifest.json"
            self.assertTrue(batch_manifest_path.is_file())
            saved_summary = json.loads(batch_manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(saved_summary["textures_extracted"], 23)
            self.assertEqual(saved_summary["errors"], [])
            self.assertEqual(
                len(list(output.rglob("0000_00.png"))),
                23,
            )

    def test_extracts_short_1312_byte_pl_trailer(self):
        # PASS45 confirms 1312-byte PL blocks carry a 256-byte EAGL trailer.
        data = bytearray(32 + 1312)
        data[:4] = b"SHPS"
        data[12:16] = b"G359"
        struct.pack_into("<II", data, 4, len(data), 1)
        data[16:20] = b"pl01"
        struct.pack_into("<I", data, 20, 32)
        data[32 + 1056:32 + 1060] = b"EAGL"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "short.ssh"
            original = literal_refpack(bytes(data))
            source.write_bytes(original)
            manifest = extract_shps(source, root / "out")
            eagl = root / "out" / "short_pl" / "pl01.eagl.bin"
            pre_eagl = root / "out" / "short_pl" / "pl01.pre_eagl.bin"
            self.assertEqual(pre_eagl.stat().st_size, 1056)
            self.assertEqual(eagl.stat().st_size, 256)
            self.assertEqual(manifest["pl_blocks"][0]["eagl"]["size"], 256)

    def test_batch_extracts_nested_ssh_files_and_records_results(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source_root = root / "staged"
            (source_root / "fighters" / "one").mkdir(parents=True)
            (source_root / "fighters" / "two").mkdir(parents=True)
            (source_root / "fighters" / "one" / "a.ssh").write_bytes(
                literal_refpack(make_shps())
            )
            (source_root / "fighters" / "two" / "b.SSH").write_bytes(
                literal_refpack(make_shps())
            )
            output_root = root / "decoded"

            from tools.shps_extract import extract_tree
            result = extract_tree(source_root, output_root)

            self.assertEqual(result["files_seen"], 2)
            self.assertEqual(result["files_extracted"], 2)
            self.assertEqual(result["errors"], [])
            self.assertTrue(
                (output_root / "fighters" / "one" / "a" / "a_pl" / "pl01.bin").is_file()
            )
            self.assertTrue(
                (output_root / "fighters" / "two" / "b" / "b_pl" / "pl02.bin").is_file()
            )
            self.assertTrue((output_root / "shps_batch_manifest.json").is_file())

    def test_refuses_to_overwrite_decoded_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "sample.ssh"
            source.write_bytes(literal_refpack(make_shps()))
            output = root / "out"
            output.mkdir()
            (output / "sample.shps").write_bytes(b"keep")
            with self.assertRaises(FileExistsError):
                extract_shps(source, output)
            self.assertEqual((output / "sample.shps").read_bytes(), b"keep")


if __name__ == "__main__":
    unittest.main()
