#!/usr/bin/env python3
"""Trace VIF commands in a flattened stream (not a VU execution emulator)."""
import argparse
import hashlib
import json
from pathlib import Path
try:
    from .ea_eagl_mesh import parse_vif
except ImportError:
    from ea_eagl_mesh import parse_vif


def trace(data):
    events = []
    for c in parse_vif(data):
        start = c["payload_offset"]
        payload = data[start:start + c["payload_size"]]
        events.append({
            "offset": c["offset"], "cmd": c["cmd"], "imm": c["imm"],
            "num": c["num"], "count": c["count"], "address": c["address"],
            "tops": c["tops"], "unsigned": c["unsigned"],
            "unpack": c["unpack"], "kick": c["kick"],
            "payload_offset": start, "payload_size": len(payload),
            "payload_sha256": hashlib.sha256(payload).hexdigest(),
            "payload_prefix_hex": payload[:32].hex(),
        })
    return events


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stream", type=Path, help="Flattened VIF binary")
    args = p.parse_args()
    print(json.dumps(trace(args.stream.read_bytes()), indent=2))


if __name__ == "__main__":
    main()
