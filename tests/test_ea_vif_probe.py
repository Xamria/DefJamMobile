import struct
import unittest
from pathlib import Path

from tools.ea_vif_probe import (
    inspect_entry,
    summarize_vif,
    summarize_vertex_aux,
    summarize_candidate_blend_tables,
)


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
            struct.pack("<3fI", 0.0, 0.0, 0.0005, value)
            for value in (0, 7, 14, 203, 7)
        )
        model = {"draws": [{"dma_provenance": {"matches_existing_stream": True}, "unpacks": [{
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
        payload = struct.pack("<3fI", 0.0, 0.0, 0.0005, 8)
        model = {"draws": [{"dma_provenance": {"matches_existing_stream": True}, "unpacks": [{
            "format": 0x0c, "vu_address": 0x07c, "count": 1,
            "payload_hex": payload.hex()
        }]}]}
        summary = summarize_vertex_aux(model)
        self.assertFalse(summary["all_fourth_components_divisible_by_7"])
        self.assertIsNone(summary["candidate_palette_slot_count"])

    def test_candidate_blend_table_checks_offsets_and_top_flag(self):
        table = struct.pack("<8f", 1, 0, 0, 0, 0.5, 0.5, 0, 0)
        aux = struct.pack("<3fI3fI", 0, 0, 0, 0, 0, 0, 0, 7)
        rows = [
            {"format": 12, "vu_address": 4, "tops": False, "count": 2, "payload_hex": table.hex(),
             "batch_index": 0, "stream_offset": 8},
            {"format": 12, "vu_address": 4, "tops": True, "count": 2, "payload_hex": table.hex()},
            {"format": 12, "vu_address": 124, "tops": True, "count": 2, "payload_hex": aux.hex(),
             "batch_index": 0, "stream_offset": 0},
        ]
        result = summarize_candidate_blend_tables({"draws": [{"dma_provenance": {"matches_existing_stream": True}, "unpacks": rows}]})
        self.assertEqual(len(result), 1)
        self.assertTrue(result[0]["all_slots_in_table"])
        self.assertEqual(result[0]["slot_max"], 1)
        self.assertEqual(result[0]["candidate_table_rows"][1], [0.5, 0.5, 0, 0])
        self.assertEqual(result[0]["vertex_references"][1]["matrix_offset_qwords"], 7)
        self.assertEqual(result[0]["vertex_references"][1]["vertex_aux_stream_offset"], 0)
        self.assertEqual(result[0]["vertex_references"][1]["vertex_aux_payload_offset"], 32)
        self.assertEqual(result[0]["vertex_references"][1]["candidate_table_row"], 1)
        rows[-1]["payload_hex"] = struct.pack("<3fI3fI", 0, 0, 0, 0, 0, 0, 0, 14).hex()
        self.assertFalse(summarize_candidate_blend_tables({"draws": [{"dma_provenance": {"matches_existing_stream": True}, "unpacks": rows}]})[0]["all_slots_in_table"])

    def test_candidate_table_persists_across_batches_and_is_replaced(self):
        first_table = struct.pack("<8f", 1, 0, 0, 0, 0.25, 0.75, 0, 0)
        second_table = struct.pack("<4f", 0.6, 0.4, 0, 0)

        def aux(batch, stream_offset, offset):
            return {
                "format": 12,
                "vu_address": 124,
                "tops": True,
                "count": 1,
                "batch_index": batch,
                "stream_offset": stream_offset,
                "payload_hex": struct.pack("<3fI", 0, 0, 0, offset).hex(),
            }

        rows = [
            {"format": 12, "vu_address": 4, "tops": False, "count": 2,
             "batch_index": 0, "stream_offset": 20, "payload_hex": first_table.hex()},
            aux(0, 4, 7),
            aux(1, 28, 7),
            {"format": 12, "vu_address": 4, "tops": False, "count": 1,
             "batch_index": 2, "stream_offset": 48, "payload_hex": second_table.hex()},
            aux(2, 52, 0),
        ]
        result = summarize_candidate_blend_tables({"draws": [{"dma_provenance": {"matches_existing_stream": True}, "unpacks": rows}]})
        self.assertEqual([row["batch_index"] for row in result], [0, 1, 2])
        self.assertTrue(all(row["all_slots_in_table"] for row in result))
        self.assertEqual(
            result[0]["vertex_references"][0]["candidate_table_values"],
            [0.25, 0.75, 0, 0],
        )
        self.assertEqual(
            result[1]["vertex_references"][0]["candidate_table_values"],
            [0.25, 0.75, 0, 0],
        )
        self.assertAlmostEqual(
            result[2]["vertex_references"][0]["candidate_table_values"][0], 0.6
        )
        self.assertAlmostEqual(
            result[2]["vertex_references"][0]["candidate_table_values"][1], 0.4
        )
        self.assertEqual([row["table_stream_offset"] for row in result], [20, 20, 48])

    def test_invalid_dma_excluded_from_summaries(self):
        payload = struct.pack("<3fI", 0, 0, 0, 7)
        row = {"format": 12, "vu_address": 124, "count": 1,
               "payload_hex": payload.hex()}
        model = {"draws": [{"dma_provenance": {"error": "invalid"},
                            "unpacks": [row]}]}
        self.assertEqual(summarize_vertex_aux(model)["record_count"], 0)
        self.assertEqual(summarize_candidate_blend_tables(model), [])

    def test_real_models_have_bounded_vif_table_references(self):
        root = Path(__file__).resolve().parents[1]
        samples = (
            (
                "V2CM.VIV", "V2CM_B1_01A.o", 473, 0,
                (0.5000002384, 0.5, 0.0, 0.0),
            ),
            (
                "V2CM.VIV", "V2CM_B1_07A.o", 487, 0,
                (0.5000007153, 0.5000002384, 0.0, 0.0),
            ),
            (
                "V2CM.VIV", "V2CM_M1_01A.o", 490, 7,
                (0.5000004768, 0.5, 0.0, 0.0),
            ),
            (
                "V2CP_2.VIV", "V2CP_120_0001_C.o", 801, 0,
                (0.5000002384, 0.5000007153, 0.0, 0.0),
            ),
        )
        assets = root / "game_data/Def.Jam.Fight.for.NY_PS2/ASSETS"
        if not all((assets / archive).is_file() for archive, _, _, _, _ in samples):
            self.skipTest("Original fighter VIV archives are not included")
        for (
            archive,
            entry,
            expected_vertices,
            expected_first_offset,
            expected_first_row,
        ) in samples:
            with self.subTest(entry=entry):
                report = inspect_entry(assets / archive, entry)
                model = report["models"][0]
                batches = model["candidate_blend_tables"]
                references = [
                    reference
                    for batch in batches
                    for reference in batch["vertex_references"]
                ]
                self.assertEqual(len(references), expected_vertices)
                self.assertTrue(all(batch["all_offsets_aligned"] for batch in batches))
                self.assertTrue(all(batch["all_slots_in_table"] for batch in batches))
                self.assertTrue(all(
                    reference["candidate_table_row"] == reference["candidate_slot"]
                    and reference["candidate_table_values"] is not None
                    for reference in references
                ))
                self.assertEqual(
                    references[0]["matrix_offset_qwords"], expected_first_offset
                )
                for actual, expected in zip(
                    references[0]["candidate_table_values"], expected_first_row
                ):
                    self.assertAlmostEqual(actual, expected, places=6)

    def test_non_unpack_commands_are_ignored(self):
        vif = (0x14000000).to_bytes(4, "little")
        self.assertEqual(summarize_vif(vif), [])


if __name__ == "__main__":
    unittest.main()
