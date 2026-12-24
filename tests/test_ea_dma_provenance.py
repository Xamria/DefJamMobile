import unittest
import struct
from types import SimpleNamespace
from tools.ea_dma_provenance import trace_dma, locate

class DmaTests(unittest.TestCase):
    def obj(self, tags, ptrs=None):
        data = bytearray(256)
        for at, ident, qwc, addr in tags:
            struct.pack_into("<II", data, at, (ident << 28) | qwc, addr)
        data[128:144] = bytes(range(16))
        return SimpleNamespace(data=bytes(data), ptr=lambda at: (ptrs or {}).get(at),
                               external=lambda at: None)

    def test_ref_end(self):
        obj = self.obj([(0, 3, 1, 128), (16, 7, 1, 0)])
        stream, spans = trace_dma(obj, 0)
        self.assertEqual(stream[:16], bytes(range(16)))
        self.assertEqual(locate(spans, 5), (133, 0))
        self.assertEqual(locate(spans, 17), (33, 16))
        self.assertIsNone(locate(spans, 32))

    def test_call_return(self):
        obj = self.obj([(0, 5, 0, 64), (16, 7, 0, 0),
                        (64, 6, 1, 0)])
        stream, spans = trace_dma(obj, 0)
        self.assertEqual(len(stream), 16)
        self.assertEqual(locate(spans, 0), (80, 64))

    def test_inline_and_invalid(self):
        obj = self.obj([(0, 3, 1, 128)])
        self.assertEqual(trace_dma(obj, 0, True)[0], bytes(range(16)))
        bad = self.obj([(0, 0, 2, 250)])
        with self.assertRaises(ValueError):
            trace_dma(bad, 0)

    def test_cycle(self):
        obj = self.obj([(0, 2, 0, 0)])
        with self.assertRaises(ValueError):
            trace_dma(obj, 0, limit=3)

if __name__ == "__main__":
    unittest.main()
