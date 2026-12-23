# EA motion resource probing

The motion archives contain paired resources with `.mnl`, `.ord` and `.orl` extensions. The new `tools/ea_motion_probe.py` is an evidence-only first pass over these pairs; it does not claim to decode animation clips or keyframes.

## Confirmed sample observations

- `MOTION/BASE00.VIV` contains `base00.mnl` (3,690 bytes), `base00.ord` (2,197,856 bytes) and `base00.orl` (220,656 bytes), as recorded in the Stage 2 archive inventory.
- The `base00.mnl` sample has a little-endian count of 709, four zero reserved bytes, and a dot-separated ASCII name list containing 709 identifiers.
- `base00.ord` begins directly with an ELF32 little-endian MIPS ET_REL header, but its ELF section table is beyond the end of the `.ord` payload.
- `MOTION/BLAZIN.VIV` contains `N0607_A.ord` and `.orl` resources that begin with the `10 FB` RefPack signature. Both are decoded independently, then concatenated in ORD+ORL order.
- The BLAZIN `.mnl` file is itself RefPack `10 FB` compressed. After decoding its 532-byte stream to 1,320 bytes, it has the same bounded name-list structure as BASE00: a little-endian count of 164, four zero reserved bytes, and a dot-separated ASCII identifier list. All 164 identifiers are unique and form exactly 82 complete adjacent `_A`/`_B` pairs (82 unique stems, no incomplete pairs). The first entries are `N06L4_A`, `N06L4_B`, `N06N9_A`, `N06N9_B`; the final entries are `N07H4_A`, `N07H4_B`, `N07H7_A`, `N07H7_B`. The six probed resources (`N0607_A/B`, `N0683_A/B`, `N06E4_A/B`) are present in this list. This establishes the BLAZIN MNL as a counted name list, not an opaque binary variant.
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
## Expanded BLAZIN sample matrix and decoded name list

The CI probe now validates six independent BLAZIN ORD/ORL pairs: `N0607_A`, `N0607_B`, `N0683_A`, `N0683_B`, `N06E4_A` and `N06E4_B`. All six decode and concatenate to valid ELF32 little-endian MIPS ET_REL objects.

Across all six samples:
- Each has exactly 42 `.rel.data` records, all type 2 (`R_MIPS_32`), and every relocation record uses symbol index 1.
- The probe now resolves that symbol-table entry rather than treating its empty name as unknown: it is an unnamed local `STT_SECTION` symbol (`type=3`, binding local) for section index 1, `.data`, with value 0. Thus the implicit addends are section-relative relocation addends targeting `.data`; after linking, these relocations resolve relative to the `.data` section base. This is stronger than merely observing that the values happen to fall within the section, but it still does not identify the semantic type of each target (clip record, table, byte stream, or other data).
- Each has 38 unique implicit addend values, exactly one zero, and all 42 values are below the corresponding `.data` size.
- The `__AnimationBank:::a` symbol is 4 bytes and begins exactly 32 bytes before the end of `.data` in every sample. The five relocation addends 14, 24, 34, 44 and 54 each resolve to a null-terminated ASCII label at the beginning of `.data`: the current object name followed by suffixes `_d`, `_f`, `_h`, `_s` and `_t`. The probe verifies these five exact string targets in all six samples. The suffix meanings remain unknown.
- The six `.data` sizes are 10,464; 11,184; 25,248; 25,776; 7,504; and 8,336 bytes respectively.
- The relocation target-offset patterns vary by sample, so they are not treated as one fixed offset template.

The 532-byte BLAZIN MNL is RefPack-compressed. Decoding produces 1,320 bytes with a 164-entry little-endian count, four reserved zero bytes, and 164 dot-separated ASCII identifiers. The list contains 82 unique stems, each represented by exactly one `_A` and one `_B` entry. All six probed object names occur in that list. The probe now emits the decoded names and validates uniqueness and complete A/B pairing.

For bounded BLAZIN objects (data sections up to 64 KiB), the JSON evidence also includes the complete raw `.data` section as hex, its SHA-256, and a byte window around every relocation target. This is intended to support byte-level structure correlation without prematurely assigning clip, channel, or pointer semantics. BASE00 is larger than this evidence limit, so its complete `.data` section is not embedded in JSON.

A separate `tools/ea_motion_batch_probe.py` now walks every identifier in the decoded 164-name BLAZIN MNL and attempts its matching `.ord`/`.orl` pair. It emits one compact record per successfully parsed object, plus explicit missing-file and parse-error lists, A/B pair completeness, relocation-count distribution, data-section size range and unique data hashes. Each record also retains the complete relocation target/addend map, the 96-byte animation-bank window, and the first 128 bytes of `.data`. CI runs this batch alongside the six detailed raw-data probes. This broad scan is intended to identify structural families and outliers across the full bank before choosing additional representative objects for deeper decoding.

The first full-bank batch completed with 162 valid objects out of 164 names, no parse errors, and two absent pairs: `N06I0_A` and `N06I0_B` (both `.ord` and `.orl` files absent). The remaining 81 A/B pairs are complete. Across all 162 objects, the same invariants hold: `.data` starts at ELF file offset 64; `.ord` decoded size is exactly `.data` size + 64; the `__AnimationBank:::a` symbol is 4 bytes at `.data` size - 32; the five name labels occur at offsets 14/24/34/44/54; all relocations use the local `.data` section symbol; every relocation addend is within `.data`; and there is exactly one zero addend per object. All relocations are type 2 (`R_MIPS_32`).

Two observed structural classes exist: 59 objects have 39 relocations and a 752-byte decoded `.orl`; 103 objects have 42 relocations and a 768-byte decoded `.orl`. Their A/B pair distribution is 40 pairs with 42/42 relocations, 18 with 39/42, 18 with 39/39, and 5 with 42/39. The `.data` sizes range from 5,280 to 56,368 bytes, and all 162 data sections have distinct SHA-256 hashes. These are format/layout observations; they do not yet identify the meaning of the five suffix labels or the payload channels.

The current evidence establishes the split-object and name-list formats and provides raw bytes for the next analysis pass. It still does not decode keyframes, timebase, interpolation, transform tracks, root motion or bone mapping.


## Full-bank relocation anchor comparison

The expanded 162-object report was compared by relocation order, not only by raw offset. This reveals a stable set of source locations relative to the end of each object's `.data` section:

- Relocation records 0, 1 and 2 target `.data` offsets exactly 12, 16 and 24 bytes before the section end in every object.
- Records 3–7 carry the five invariant string addends 54, 44, 34, 24 and 14. They point to the five verified object-name labels near the start of `.data`.
- Every object has a final three-relocation sequence whose first and last implicit addends are exactly 64 and 76. In the 39-relocation class this sequence occupies records 36–38; in the 42-relocation class it occupies records 39–41. The middle addend varies by object.
- These checks hold for all 162 valid objects. The batch JSON now records each relocation target's `offset_from_data_end` and reports the count satisfying the tail-anchor pattern. Tests assert the shared end-relative offsets and the 64 / variable / 76 terminal sequence.

This is a structural alignment across the bank, not a decoded schema. In particular, the words at the fixed tail locations and the variable middle addend have not been assigned animation, clip, channel or pointer semantics. The 39-versus-42 relocation difference appears as three additional relocation entries before the final anchor sequence in the 42-entry class; the exact meaning of those extra references remains open.
