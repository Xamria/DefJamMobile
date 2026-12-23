# EA motion resource probing

The motion archives contain paired resources with `.mnl`, `.ord` and `.orl` extensions. The new `tools/ea_motion_probe.py` is an evidence-only first pass over these pairs; it does not claim to decode animation clips or keyframes.

## Confirmed sample observations

- `MOTION/BASE00.VIV` contains `base00.mnl` (3,690 bytes), `base00.ord` (2,197,856 bytes) and `base00.orl` (220,656 bytes), as recorded in the Stage 2 archive inventory.
- The `base00.mnl` sample has a little-endian count of 709, four zero reserved bytes, and a dot-separated ASCII name list containing 709 identifiers.
- `base00.ord` begins directly with an ELF32 little-endian MIPS ET_REL header, but its ELF section table is beyond the end of the `.ord` payload.
- `MOTION/BLAZIN.VIV` contains `N0607_A.ord` and `.orl` resources that begin with the `10 FB` RefPack signature. Both are decoded independently, then concatenated in ORD+ORL order.
- The BLAZIN `.mnl` file does not match the counted-ASCII BASE00 variant and is intentionally retained as an opaque variant. The probe does not infer a shared MNL schema from the BASE00 sample.
- The key structural finding is that the decoded `.ord` and `.orl` payloads together form a valid ELF32 little-endian MIPS ET_REL object: the ELF header starts in `.ord`, while section-table and string/symbol metadata extend into `.orl`. This split-object layout is validated on both the unwrapped BASE00 pair and the RefPack-wrapped BLAZIN pair. The combined BASE00 ELF has a 2,197,792-byte `.data` section and 27,527 `.rel.data` relocations; the BLAZIN `N0607_A` ELF has a 10,464-byte `.data` section and 42 `.rel.data` relocations. Both expose a named `__AnimationBank:::a` symbol of size 4 at the end of `.data` (offset 2,197,760 in BASE00 and 10,432 in BLAZIN). All observed relocations are MIPS `R_MIPS_32` (type 2); their target offsets span 25,772–2,197,780 in BASE00 and 580–10,452 in BLAZIN. The symbol table has only two named symbols in each sample, and the relocation records use symbol index 1 without a named symbol, so these offsets cannot yet be translated into named clip or bone references. The probe preserves named symbol values/sizes, raw data windows around the animation-bank anchor, relocation offset ranges and symbol-index counts.
- The latest probe also reads the 32-bit little-endian word already stored at each `.rel.data` target (the implicit addend in this REL representation). Every target is in bounds: 27,527/27,527 for BASE00 and 42/42 for BLAZIN. Every observed word is numerically below the corresponding `.data` section size. BASE00 has 23,260 distinct values, one zero, and a range of 0–2,183,576; BLAZIN has 38 distinct values, one zero, and a range of 0–10,404. The most frequent BASE00 value is 32,376 (570 occurrences); the most frequent BLAZIN value is 428 (4 occurrences). These distributions are useful for locating repeated references and candidate data regions, but being within the section bounds does not prove that every addend is a pointer or that it identifies an animation clip. In particular, some BLAZIN values are not four-byte aligned. The probe therefore reports the raw values and counts without assigning pointer, clip, or channel semantics.

## Probe output

For each pair, the JSON report records:
- raw and decoded sizes and SHA-256 hashes;
- whether `.ord` and `.orl` were RefPack-wrapped;
- validated combined ORD+ORL ELF class, endianness, MIPS machine ID, section sizes, symbol and relocation summaries;
- a conservative BASE00 counted-name-list check when its header and ASCII token structure match;
- raw and decoded `.orl` prefix, printable-byte ratio and selected marker counts;
- bounded implicit-addend counts, zero/unique/min/max statistics, in-section count and most-common values for `.rel.data` entries.

The probe preserves original resources and writes only a new JSON report when an output path is supplied.

## Not decoded yet

The split ELF structure is now established for two representative pairs, but no claim is made about animation frame count, timebase, channel encoding, interpolation, compressed transform tracks, root motion, bone mapping or how MNL/ORD/ORL are assembled at runtime. The next analysis should correlate implicit-addend target locations and values with surrounding raw `.data` bytes and compare independent clips/banks. Since the relocation symbol index is unnamed in both current samples and the values alone do not establish semantics, no clip or bone decoder should be implemented from these statistics alone.
## Expanded BLAZIN sample matrix

The CI motion probe now includes five additional independently named BLAZIN ORD/ORL pairs (`N0607_B`, `N0683_A`, `N0683_B`, `N06E4_A` and `N06E4_B`) alongside the original `N0607_A` sample. Each pair is decoded independently and concatenated in ORD+ORL order, then checked as a split ELF32 little-endian MIPS object with in-bounds `.rel.data` targets and an `__AnimationBank:::` anchor. The test deliberately does not assume that the BLAZIN MNL is a decoded name list or that in-range addends are pointers. Per-sample counts and data layouts will be recorded only after the corresponding CI artifact is inspected.
