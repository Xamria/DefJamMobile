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

## Scope boundary

PL data and its EAGL attachment trailer are extracted raw. The `EAGL240`
attachment identifies itself as runtime texture-management data; it is **not**
a decoded image and is not labelled PNG/TGA. The next graphics stage must
identify the PS2 texture payload, pixel format, dimensions, palette/swizzle
rules and validate a real rendered sample before producing Godot textures.
