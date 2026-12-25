import struct
import unittest
from types import SimpleNamespace

from tools.ea_eagl_mesh import EaglFormatError, validated_dma_stream


class StrictDmaGateTests(unittest.TestCase):
    def make_object(self, words, relocations=None):
        data = bytearray(256)
        for offset, word, address in words:
            struct.pack_into("<II", data, offset, word, address)
        data[128:144] = bytes(range(16))
        relocations = relocations or {}
        return SimpleNamespace(
            data=bytes(data),
            ptr=lambda at: relocations.get(at),
            external=lambda at: None,
            word=lambda at: struct.unpack_from("<I", data, at)[0]
            if 0 <= at <= len(data) - 4 else 0,
        )

    def test_valid_refe_stream_matches_legacy_flattening(self):
        obj = self.make_object([(0, 0x00000001, 128)])
        self.assertEqual(validated_dma_stream(obj, 0, False), bytes(range(16)))

    def test_call_return_into_non_tag_data_is_rejected(self):
        # CALL to a one-tag subchain ending in RET returns to offset 0x10.
        # That continuation contains ordinary data, not another DMA tag.
        obj = self.make_object(
            [(0, 0x50000000, 64), (16, 0x00000002, 250), (64, 0x60000000, 0)],
            {4: 64},
        )
        with self.assertRaises(ValueError):
            validated_dma_stream(obj, 0, False)

    def test_inline_reference_is_bounds_checked(self):
        obj = self.make_object([(0, 0x00000001, 128)])
        self.assertEqual(validated_dma_stream(obj, 0, True), bytes(range(16)))


if __name__ == "__main__":
    unittest.main()
