import unittest

from tools.ea_vif_probe import summarize_vif


class VifProbeTests(unittest.TestCase):
    def test_records_unknown_unpack_formats_without_classifying_them(self):
        # VIF UNPACK V4-16, NUM=2, VU address=0x120, unsigned and TOPS.
        cmd = 0x6d
        num = 2
        imm = 0xC120
        word = (cmd << 24) | (num << 16) | imm
        payload = bytes(range(16))
        vif = word.to_bytes(4, "little") + payload
        rows = summarize_vif(vif)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["format"], 0x0d)
        self.assertEqual(row["count"], 2)
        self.assertEqual(row["vu_address"], 0x120)
        self.assertTrue(row["unsigned"])
        self.assertTrue(row["tops"])
        self.assertEqual(row["payload_size"], 16)
        self.assertEqual(row["payload_prefix_hex"], payload.hex())
        self.assertEqual(row["payload_hex"], payload.hex())
        self.assertNotIn("skin_weights", row)

    def test_kick_commands_separate_vertex_batches(self):
        def unpack(payload):
            word = (0x6c << 24) | (1 << 16) | 0x007c
            return word.to_bytes(4, "little") + payload
        kick = (0x14000000).to_bytes(4, "little")
        vif = unpack(bytes(16)) + kick + unpack(bytes([1]) * 16)
        rows = summarize_vif(vif)
        self.assertEqual([row["batch_index"] for row in rows], [0, 1])

    def test_non_unpack_commands_are_ignored(self):
        vif = (0x14000000).to_bytes(4, "little")
        self.assertEqual(summarize_vif(vif), [])


if __name__ == "__main__":
    unittest.main()
