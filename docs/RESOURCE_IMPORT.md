# Fighter resource import pipeline

This is the first implementation step for replacing the procedural fighter placeholders with original game data. It stages source resources for later format decoders; it does **not** claim that PS2 model or animation files are already converted to Godot meshes.

## Selected source archives

The completed resource inventory and BIGF extraction research identify these relevant archives:

- `ASSETS/V2CM.VIV`
- `ASSETS/V2CP_0.VIV` through `ASSETS/V2CP_3.VIV`
- `ASSETS/V2IP.VIV`, `V2TA.VIV`, and `V2WP.VIV`
- `MOTION/BASE00.VIV`, `BLAZIN.VIV`, and `WRES_ALL.VIV`

The importer stages model/object (`.o`), SHPS texture (`.ssh`), animation map/list (`.mnl`), animation data (`.ord`, `.orl`), and supporting XML/data resources. The original ISO dump and source archives are read-only.

## Run

From the repository root:

```bash
python3 tools/resource_import.py \
  --source-root game_data/Def.Jam.Fight.for.NY_PS2 \
  --output /path/outside/the/repository/defjam-fighter-import \
  --profile fighters --dry-run
```

If the dry run validates all eleven archives, repeat without `--dry-run` to stage the selected files. The output folder must be new/empty for paths being written; the tool refuses to overwrite existing files. It writes a SHA-256 manifest alongside the staged resources.

## Tests

```bash
python3 -m unittest tests.test_resource_import -v
```

## Safety and limitations

- Supports the BIGF and BIG4 directory layout documented in `game_data/DEFJAM_STAGE02_FORMAT_ANALYSIS/evidence/BIG_ENTRY_LAYOUT.txt`.
- Checks archive length, entry count, every payload range, and path traversal before writing.
- Copies payloads in bounded chunks and verifies their sizes and SHA-256 hashes.
- Never edits or deletes the original archive files.
- The output is an intermediate staging bundle. `.o`, `.ssh`, `.mnl`, `.ord`, and `.orl` still require format-specific decoding and conversion before Godot can render original characters and play their animations.
