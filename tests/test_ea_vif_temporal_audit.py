import unittest
from tools.ea_vif_temporal_audit import audit


class TemporalAuditTests(unittest.TestCase):
    def test_table_must_precede_aux_in_same_batch(self):
        def row(addr, offset, count=1):
            return dict(format=12, vu_address=addr, tops=False,
                        batch_index=0, stream_offset=offset, count=count)
        model = {"draws": [{"unpacks": [
            row(124, 0), row(4, 20), row(124, 40), row(4, 60)
        ]}]}
        self.assertEqual(audit(model), {
            "aux_records": 2, "no_preceding_table": 1,
            "different_table_from_batch_only": 1,
        })

    def test_draws_do_not_share_tables(self):
        table = dict(format=12, vu_address=4, tops=False, batch_index=0,
                     stream_offset=0, count=1)
        aux = dict(table, vu_address=124, stream_offset=20)
        self.assertEqual(audit({"draws": [{"unpacks": [table]},
                                          {"unpacks": [aux]}]})["no_preceding_table"], 1)


if __name__ == "__main__":
    unittest.main()
