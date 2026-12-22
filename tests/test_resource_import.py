import struct
import tempfile
import unittest
from pathlib import Path

from tools.resource_import import ArchiveFormatError, read_archive_index, _safe_relative_name


def make_bigf(path: Path, entries: list[tuple[str, bytes]]) -> None:
    # The documented Def Jam BIGF layout has a 24-byte header. The first
    # entry's offset/size live at 0x10/0x14; later pairs precede each name.
    directory = bytearray(24)
    directory[0:4] = b"BIGF"
    struct.pack_into("<I", directory, 4, 0)
    struct.pack_into(">I", directory, 8, len(entries))
    struct.pack_into(">I", directory, 12, 24)

    name_records = []
    cursor = 24
    for index, (name, payload) in enumerate(entries):
        if index:
            cursor += 8
        encoded = name.encode("ascii") + b"\0"
        name_records.append((cursor, encoded, payload))
        cursor += len(encoded)

    payload_offset = cursor
    payloads = bytearray()
    for index, (name_offset, encoded, payload) in enumerate(name_records):
        offset = payload_offset + len(payloads)
        if index == 0:
            struct.pack_into(">I", directory, 16, offset)
            struct.pack_into(">I", directory, 20, len(payload))
        else:
            previous_end = name_records[index - 1][0] + len(name_records[index - 1][1])
            struct.pack_into(">I", directory, previous_end, offset)
            struct.pack_into(">I", directory, previous_end + 4, len(payload))
        payloads.extend(payload)

    for name_offset, encoded, _payload in name_records:
        end = name_offset + len(encoded)
        if len(directory) < end:
            directory.extend(b"\0" * (end - len(directory)))
        directory[name_offset:end] = encoded

    total_size = len(directory) + len(payloads)
    struct.pack_into("<I", directory, 4, total_size)
    path.write_bytes(directory + payloads)


class BigArchiveTests(unittest.TestCase):
    def test_reads_two_entries_and_checks_offsets(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "sample.viv"
            make_bigf(archive, [("one.o", b"model"), ("textures/two.ssh", b"texture")])
            magic, entries = read_archive_index(archive)
            self.assertEqual(magic, "BIGF")
            self.assertEqual([e.name for e in entries],
                             ["one.o", "textures/two.ssh"])
            data = archive.read_bytes()
            self.assertEqual(data[entries[0].offset:entries[0].offset + entries[0].size],
                             b"model")
            self.assertEqual(data[entries[1].offset:entries[1].offset + entries[1].size],
                             b"texture")

    def test_rejects_path_traversal(self):
        with self.assertRaises(ArchiveFormatError):
            _safe_relative_name("../outside.bin")
        with self.assertRaises(ArchiveFormatError):
            _safe_relative_name("/absolute.bin")

    def test_rejects_unknown_signature(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "bad.viv"
            archive.write_bytes(b"NOPE" + b"\0" * 40)
            with self.assertRaises(ArchiveFormatError):
                read_archive_index(archive)

    def test_rejects_truncated_header(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "short.viv"
            archive.write_bytes(b"BIGF" + b"\0" * 8)
            with self.assertRaises(ArchiveFormatError):
                read_archive_index(archive)


if __name__ == "__main__":
    unittest.main()
