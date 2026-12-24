import hashlib
import struct
import unittest
from tools.ea_vif_command_trace import trace


class CommandTraceTests(unittest.TestCase):
    def test_non_unpack_and_kick_are_preserved(self):
        # STCYCL, STROW (16 bytes), MSCAL.
        payload = bytes(range(16))
        stream = struct.pack("<II", 0x01000101, 0x30000000) + payload + struct.pack("<I", 0x14000000)
        events = trace(stream)
        self.assertEqual([e["cmd"] for e in events], [1, 0x30, 0x14])
        self.assertEqual(events[1]["payload_sha256"], hashlib.sha256(payload).hexdigest())
        self.assertTrue(events[2]["kick"])
        self.assertEqual(events[2]["offset"], 24)

    def test_unpack_metadata(self):
        stream = struct.pack("<I", 0x6c018004) + bytes(16)
        event = trace(stream)[0]
        self.assertTrue(event["unpack"])
        self.assertTrue(event["tops"])
        self.assertEqual(event["address"], 4)
        self.assertEqual(event["payload_size"], 16)


if __name__ == "__main__":
    unittest.main()
