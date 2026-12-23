import unittest

from tools.ea_vif_batch_probe import summarize_inventory


class VifBatchProbeTests(unittest.TestCase):
    def test_aggregates_formats_addresses_and_duplicate_payloads(self):
        row = {"format": 13, "vu_address": 4, "payload_sha256": "same"}
        results = [
            {"archive": "A.VIV", "models": [{"draws": [{"unpacks": [row, row]}]}]},
            {"archive": "A.VIV", "models": [{"draws": [{"unpacks": [
                {"format": 12, "vu_address": 124, "payload_sha256": "other"}
            ]}]}]},
        ]
        summary = summarize_inventory(results)
        self.assertEqual(summary["entry_count"], 2)
        self.assertEqual(summary["model_count"], 2)
        self.assertEqual(summary["draw_count"], 2)
        self.assertEqual(summary["unpack_count"], 3)
        self.assertEqual(summary["format_counts"], {"0xC": 1, "0xD": 2})
        self.assertEqual(summary["vu_address_counts"], {"0x004": 2, "0x07C": 1})
        self.assertEqual(summary["repeated_payload_hashes"], {"same": 2})


if __name__ == "__main__":
    unittest.main()
