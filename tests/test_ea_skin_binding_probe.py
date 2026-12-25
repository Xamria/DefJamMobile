import unittest
from pathlib import Path

from tools.ea_skin_binding_probe import probe_skin_binding


class EASkinBindingProbeTests(unittest.TestCase):
    def test_real_models_have_candidate_weights_but_unresolved_joint_ids(self):
        root = Path(__file__).resolve().parents[1]
        assets = root / "game_data/Def.Jam.Fight.for.NY_PS2/ASSETS"
        samples = (
            (assets / "V2CM.VIV", "V2CM_B1_01A.o", 13, 30),
            (assets / "V2CM.VIV", "V2CM_B1_07A.o", 13, 30),
            (assets / "V2CM.VIV", "V2CM_M1_01A.o", 13, 29),
            (assets / "V2CP_2.VIV", "V2CP_120_0001_C.o", 94, 30),
        )
        if not all(archive.is_file() for archive, _, _, _ in samples):
            self.skipTest("Original fighter VIV archives are not included")
        for archive, entry, expected_bones, expected_slots in samples:
            with self.subTest(entry=entry):
                report = probe_skin_binding(archive, entry)
                self.assertEqual(report["verified_bone_count"], expected_bones)
                self.assertEqual(report["binding_status"], "unresolved_joint_ids")
                self.assertIsNone(report["slot_to_bone"])
                self.assertEqual(report["palette_slot_min"], 0)
                self.assertGreaterEqual(report["palette_slot_count"], 1)
                self.assertEqual(report["palette_slot_count"], expected_slots)
                self.assertTrue(all(slot["all_rows_finite"] for slot in report["slots"]))
                self.assertTrue(all(slot["all_rows_normalized"] for slot in report["slots"]))
                if expected_bones == 13:
                    self.assertGreater(len(report["palette_slots_exceed_bone_count"]), 0)


if __name__ == "__main__":
    unittest.main()
