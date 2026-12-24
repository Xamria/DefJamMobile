import unittest

from tools.ea_vif_probe import summarize_vif, summarize_vertex_aux, summarize_candidate_blend_tables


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

    def test_vertex_aux_summary_reports_aligned_palette_slot_candidates(self):
        payload = b"".join(
            __import__("struct").pack("<3fI", 0.0, 0.0, 0.0005, value)
            for value in (0, 7, 14, 203, 7)
        )
        model = {"draws": [{"unpacks": [{
            "format": 0x0c, "vu_address": 0x07c, "count": 5,
            "payload_hex": payload.hex()
        }]}]}
        summary = summarize_vertex_aux(model)
        self.assertEqual(summary["record_count"], 5)
        self.assertEqual(summary["unique_fourth_component_count"], 4)
        self.assertTrue(summary["all_fourth_components_divisible_by_7"])
        self.assertEqual(summary["candidate_palette_slot_count"], 4)
        self.assertEqual(summary["candidate_palette_slot_min"], 0)
        self.assertEqual(summary["candidate_palette_slot_max"], 29)

    def test_vertex_aux_summary_does_not_infer_slots_from_unaligned_values(self):
        import struct
        payload = struct.pack("<3fI", 0.0, 0.0, 0.0005, 8)
        model = {"draws": [{"unpacks": [{
            "format": 0x0c, "vu_address": 0x07c, "count": 1,
            "payload_hex": payload.hex()
        }]}]}
        summary = summarize_vertex_aux(model)
        self.assertFalse(summary["all_fourth_components_divisible_by_7"])
        self.assertIsNone(summary["candidate_palette_slot_count"])

    def test_candidate_blend_table_checks_offsets_and_top_flag(self):
        import struct
        table = struct.pack("<8f", 1, 0, 0, 0, 0.5, 0.5, 0, 0)
        aux = struct.pack("<3fI3fI", 0, 0, 0, 0, 0, 0, 0, 7)
        rows = [
            {"format": 12, "vu_address": 4, "tops": False, "count": 2, "payload_hex": table.hex()},
            {"format": 12, "vu_address": 4, "tops": True, "count": 2, "payload_hex": table.hex()},
            {"format": 12, "vu_address": 124, "tops": True, "count": 2, "payload_hex": aux.hex()},
        ]
        result = summarize_candidate_blend_tables({"draws": [{"unpacks": rows}]})
        self.assertEqual(len(result), 1)
        self.assertTrue(result[0]["all_slots_in_table"])
        self.assertEqual(result[0]["slot_max"], 1)
        self.assertEqual(result[0]["candidate_weights"][1], [0.5, 0.5, 0, 0])
        rows[-1]["payload_hex"] = struct.pack("<3fI3fI", 0, 0, 0, 0, 0, 0, 0, 14).hex()
        self.assertFalse(summarize_candidate_blend_tables({"draws": [{"unpacks": rows}]})[0]["all_slots_in_table"])

    def test_non_unpack_commands_are_ignored(self):
        vif = (0x14000000).to_bytes(4, "little")
        self.assertEqual(summarize_vif(vif), [])


if __name__ == "__main__":
    unittest.main()
