"""Trace DMA source-chain provenance without interpreting VIF or VU state."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Span:
    stream_offset: int
    source_offset: int
    length: int
    tag_offset: int
    tag_id: int

def trace_dma(obj, start, inline=False, variant=0, limit=100000):
    """Return flattened bytes and spans; reject missing/out-of-range data."""
    data = obj.data
    def word(at):
        if at < 0 or at + 4 > len(data):
            raise ValueError(f"DMA word outside data: {at:#x}")
        return int.from_bytes(data[at:at+4], "little")
    def address(at):
        target = obj.ptr(at)
        if target is not None:
            return target
        if obj.external(at):
            raise ValueError(f"Unresolved DMA relocation at {at:#x}")
        return word(at)
    out = bytearray()
    spans = []
    def take(src, qwc, tag, ident):
        n = qwc * 16
        if not n:
            return
        if src < 0 or src + n > len(data) or len(out) + n > 64*1024*1024:
            raise ValueError(f"Invalid DMA payload at {src:#x}, size {n}; tag {tag:#x}, id {ident}, stream {len(out):#x}, data size {len(data):#x}")
        spans.append(Span(len(out), src, n, tag, ident))
        out.extend(data[src:src+n])
    if inline:
        take(address(start+4), word(start)&65535, start, (word(start)>>28)&7)
        return bytes(out), spans
    table = 0
    while table < 64:
        at = start + table*16
        if at+8 > len(data):
            break
        tag = word(at)
        if (tag>>28)&7 != 5 or tag&65535 or obj.ptr(at+4) is None:
            break
        table += 1
    if table > 1:
        start = address(start + min(max(variant, 0), table-1)*16 + 4)
    at, stack = start, []
    for _ in range(limit):
        tag = word(at)
        if at+16 > len(data):
            raise ValueError("Truncated DMA tag")
        qwc, ident = tag & 65535, (tag>>28)&7
        if ident in (0, 3, 4):
            if qwc:
                take(address(at+4), qwc, at, ident)
            if ident == 0:
                return bytes(out), spans
            at += 16
        else:
            take(at+16, qwc, at, ident)
            if ident == 7:
                return bytes(out), spans
            if ident == 6:
                if not stack:
                    return bytes(out), spans
                at = stack.pop()
            elif ident == 5:
                stack.append(at+16+qwc*16)
                at = address(at+4)
            elif ident == 2:
                at = address(at+4)
            else:
                at += 16+qwc*16
    raise ValueError("DMA chain did not terminate")

def locate(spans, offset):
    """Map a stream byte to its original .data offset and tag."""
    for s in spans:
        if s.stream_offset <= offset < s.stream_offset+s.length:
            return s.source_offset+offset-s.stream_offset, s.tag_offset
    return None
