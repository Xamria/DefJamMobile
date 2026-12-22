# Resource Name Table Analysis

- Reconstructed objects: 306
- Reconstruction errors: 0
- Objects with candidate name table: 142

## Family summary

| Family | Objects | With table | Total names | Common end candidates |
|---|---:|---:|---:|---|
| `MOTION/BASE00.VIV.contents` | 1 | 1 | 3545 | 0x63AA (1) |
| `MOTION/BLAZIN.VIV.contents` | 164 | 0 | 0 |  |
| `MOTION/WRES_ALL.VIV.contents` | 141 | 141 | 8345 | 0xB3 (10), 0x301 (6), 0x2CF (5), 0x365 (5), 0x2A2 (4) |

## Interpretation limits

The end offset is a candidate based on consecutive NUL-terminated identifier strings. It is not yet a proven format boundary.
Relocations are compared against that candidate boundary; their presence or absence alone does not establish field semantics.
