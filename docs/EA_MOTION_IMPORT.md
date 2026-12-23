# EA motion resource probing

The motion archives contain paired resources with `.mnl`, `.ord` and `.orl` extensions. The new `tools/ea_motion_probe.py` is an evidence-only first pass over these pairs; it does not claim to decode animation clips or keyframes.

## Confirmed sample observations

- `MOTION/BASE00.VIV` contains `base00.mnl` (3,690 bytes), `base00.ord` (2,197,856 bytes) and `base00.orl` (220,656 bytes), as recorded in the Stage 2 archive inventory.
- The `base00.mnl` sample has a little-endian count of 709, four zero reserved bytes, and a dot-separated ASCII name list containing 709 identifiers.
- `base00.ord` begins directly with an ELF32 little-endian MIPS ET_REL header.
- `MOTION/BLAZIN.VIV` contains `N0607_A.ord` and `N0607_A.orl` resources that begin with the `10 FB` RefPack signature. The decoded `.ord` payload is checked as ELF32 little-endian MIPS ET_REL by the probe.
- The BLAZIN `.mnl` file does not match the counted-ASCII BASE00 variant and is intentionally retained as an opaque variant. The probe does not infer a shared MNL schema from the BASE00 sample.
- The `.orl` companion is decompressed when RefPack-wrapped and recorded with hashes, sizes, prefix bytes and selected marker counts. Those observations do not establish its field layout or semantic relationship to the `.ord` object.

## Probe output

For each pair, the JSON report records:
- raw and decoded sizes and SHA-256 hashes;
- whether `.ord` and `.orl` were RefPack-wrapped;
- validated `.ord` ELF class, endianness, MIPS machine ID, section sizes, symbol and relocation summaries;
- a conservative BASE00 counted-name-list check when its header and ASCII token structure match;
- `.orl` prefix, printable-byte ratio and selected marker counts.

The probe preserves original resources and writes only a new JSON report when an output path is supplied.

## Not decoded yet

No claim is made about animation frame count, timebase, channel encoding, interpolation, compressed transform tracks, root motion, bone mapping or how MNL/ORD/ORL are assembled at runtime. The next analysis must compare `.ord` symbol/section structures and `.orl` companion bytes across multiple independent clips, then correlate stable references with the verified model bone metadata before any animation decoder is implemented.