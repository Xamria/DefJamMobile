# SHPS / PL extraction

The Stage 02 analysis already established the relevant on-disk layout (PASS73,
PASS74 and PASS76). This tool reuses those findings; it is not a new format
survey.

## Run

After staging the fighter archives with \`tools/resource_import.py\`, choose a
single extracted \`.ssh\` file and run:

\`\`\`sh
python tools/shps_extract.py path/to/fighter.ssh build/shps/fighter
\`\`\`

The output directory receives:

- \`fighter.shps\`: RefPack-decoded SHPS container.
- \`fighter_pl/plNN.bin\`: each validated PL block, copied byte-for-byte.
- \`shps_extract_manifest.json\`: source and decoded hashes, sizes, offsets,
  block names and output paths.

The source \`.ssh\` is read-only. Existing output files are never overwritten.
Use a fresh output directory for each source file.

## Validated layout

- RefPack wrapper: \`10 FB\`, followed by a 24-bit big-endian decoded size.
- Decoded container signature: \`SHPS\`.
- SHPS decoded size and directory count: little-endian 32-bit values at offsets
  \`0x04\` and \`0x08\`.
- Directory starts at \`0x18\`; each entry is an 8-byte record containing a
  four-byte ASCII name and a little-endian 32-bit offset.
- \`plNN\` records are sorted by offset. A block ends at the next PL offset,
  or at the end of the decoded container for the final block. The EAGL attachment begins at `0x420` inside the PL block; the audited
block variants produce 352-byte trailers for 1408-byte blocks and 256-byte
trailers for 1312-byte blocks.

These rules are grounded in the completed Stage 02 PASS73/74/76 reports. The
full audit decoded 5,609 SHPS files successfully and recorded 3,386 PL entries.
Some SSH files use other wrappers and are intentionally rejected by this
RefPack-specific tool.

## EA entry parsing (schema 3)

The pre-EAGL region is not automatically treated as pixel data. It is preserved
as `plNN.pre_eagl.bin` and its first 16 bytes are checked as an EA old-shape
entry header. For a confirmed sample (`V2CP_210_0002_A01_01`, `pl01`):

- entry type is `0x21` (decimal 33), an EA palette-entry type;
- declared entry size is `0x410` (1040 bytes), including its 16-byte header;
- width/height fields are 256 × 1;
- the entry contains 1024 bytes of palette data;
- 16 bytes remain between the end of that entry and the audited EAGL boundary
  at `0x420`.

The extractor only emits `.palette.bin` when the entry type is in the known EA
palette-type set and the declared entry size is within the pre-EAGL region.
This does not yet associate the palette with an image entry or decode pixels.
The other PL variants must be classified from their own headers before
generalizing this sample's interpretation.


## Indexed texture export

The separate texture exporter consumes either a RefPack-wrapped `.ssh` file or
a decoded `.shps` container:

```sh
python tools/ea_texture_extract.py path/to/sample.shps build/textures/sample
python tools/ea_texture_extract.py path/to/decoded_shps_directory build/all-textures
```

Directory mode recursively processes `.ssh`, `.shps`, and `.decoded` files,
preserves their relative paths, and writes `ea_texture_batch_manifest.json`
with per-file counts and errors. It never overwrites existing outputs.

It parses the full SHPS directory (including non-PL entries), locates EA type-2
8bpp image records, reads their attached type-33/type-59 RGBA8888 palettes,
applies the PS2 256-color palette ordering when the palette swizzle flag is set,
handles 4-byte row alignment and 16-byte image-block alignment, converts GS
alpha values (0..128, where 128 is opaque) to PNG alpha (0..255), and writes
RGBA PNG files plus `ea_texture_manifest.json`. Unsupported image
types are skipped rather than guessed.

A real repository sample has a `0000` image entry with type `0x02`, dimensions
108 × 28, 3024 indexed bytes, and an attached 1024-byte type-`0x21` RGBA8888
palette. Its palette swizzle flag is set; the image entry's swizzle flag is not. PS2
palette alpha is scaled from the GS 0..128 range before PNG export.
The real-sample regression test exercises this complete extraction path across
all 23 audited SHPS samples. In particular, the 52 × 22 and 35 × 58 samples
confirm row stride `align4(width)` and stored image size `align16(row_stride × height)`;
trailing alignment bytes are not treated as pixels.

## Scope boundary

PL blocks and EAGL attachment trailers remain byte-for-byte preserved. The
`EAGL240` attachment is runtime texture-management data; it is **not** a
decoded image. EA palette chunks and type-2 indexed images are now parsed, and the supported
8bpp/RGBA8888 path exports PNG. Other EA image types, compressed entries,
4bpp textures, and any additional swizzle variants remain unsupported until
they receive their own verified fixtures.
