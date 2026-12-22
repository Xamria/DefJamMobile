# ORD/ORL Header Structure

## .ord
- Files: 306
- Size min/median/max: 4948 / 33493 / 2197856

### Stable byte ranges (at least 95% agreement)
- 0x00–0x01: `10fb` (agreement 0.9967)
- 0x05–0x14: `e17f454c460101010014000303010008` (agreement 0.9967)
- 0x16–0x16: `00` (agreement 1.0)

### Frequent markers
- 4c46 at 0x8: 305 files
- 4c46 at 0x2: 1 files

### Smallest examples
- `MOTION/BLAZIN.VIV.contents/N06K5_B.ord` — 4948 bytes
- `MOTION/BLAZIN.VIV.contents/N06L5_B.ord` — 5190 bytes
- `MOTION/BLAZIN.VIV.contents/N06G4_B.ord` — 5323 bytes

### Largest examples
- `MOTION/BASE00.VIV.contents/base00.ord` — 2197856 bytes
- `MOTION/WRES_ALL.VIV.contents/wres112.ord` — 754944 bytes
- `MOTION/WRES_ALL.VIV.contents/wres140.ord` — 727499 bytes
## .orl
- Files: 306
- Size min/median/max: 326 / 346 / 220656

### Stable byte ranges (at least 95% agreement)
- 0x00–0x02: `10fb00` (agreement 0.9967)
- 0x05–0x68: `e3002e64617461002e7368737472746162000914070a07796d0f2372656c1000e55f5f4541474c5f544f4f4c4c49425f56455253494f4e3a3a9040163a022f2d34e2416e696d6174696f6e42616e01286b184a9b0000e003000100110b02010304010f21` (agreement 0.9967)
- 0x6B–0x6B: `32` (agreement 0.9967)
- 0x6D–0x6D: `0f` (agreement 0.9967)

### Frequent markers
- 2e64617461 at 0x7: 305 files
- 2e7368737472746162 at 0xD: 305 files
- 2e64617461 at 0x1: 1 files
- 2e64617461 at 0x25: 1 files
- 2e7368737472746162 at 0x7: 1 files
- 2e737472746162 at 0x11: 1 files
- 2e73796d746162 at 0x19: 1 files
- 2e72656c at 0x21: 1 files

### Smallest examples
- `MOTION/BLAZIN.VIV.contents/N06M7_A.orl` — 326 bytes
- `MOTION/BLAZIN.VIV.contents/N06F4_A.orl` — 328 bytes
- `MOTION/BLAZIN.VIV.contents/N06I6_A.orl` — 329 bytes

### Largest examples
- `MOTION/BASE00.VIV.contents/base00.orl` — 220656 bytes
- `MOTION/WRES_ALL.VIV.contents/wres089.orl` — 22898 bytes
- `MOTION/WRES_ALL.VIV.contents/wres100.orl` — 22483 bytes