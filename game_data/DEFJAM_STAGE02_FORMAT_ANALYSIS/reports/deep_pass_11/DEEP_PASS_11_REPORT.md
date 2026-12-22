# Deep Pass 11 — AI Rule Reconstruction

## Summary
```json
{
  "trigger_files": 152,
  "parsed_trigger_files": 143,
  "parse_methods": {
    "trigger_fragment": 3,
    "direct": 140,
    "failed": 9
  },
  "trigger_rules_extracted": 1727,
  "unique_condition_tests": 26,
  "unique_behaviors": 25,
  "unique_profile_ids_from_matrix": 145,
  "profile_ids_without_files": [],
  "trigger_files_not_in_matrix": [
    "trig1000",
    "trig1001",
    "trig1002",
    "trig1003",
    "trig1004",
    "trig1005",
    "trig9999"
  ],
  "behavior_xml_occurrences": 0,
  "elapsed_scope_xml_files": 874,
  "parse_errors": [
    {
      "file": "ASSETS/AI/AI.VIV.contents/assets/ai/trig0018.xml",
      "error": "unparseable"
    },
    {
      "file": "ASSETS/AI/AI.VIV.contents/assets/ai/trig0020.xml",
      "error": "unparseable"
    },
    {
      "file": "ASSETS/AI/AI.VIV.contents/assets/ai/trig0023.xml",
      "error": "unparseable"
    },
    {
      "file": "ASSETS/AI/AI.VIV.contents/assets/ai/trig1000.xml",
      "error": "unparseable"
    },
    {
      "file": "ASSETS/AI/AI.VIV.contents/assets/ai/trig1001.xml",
      "error": "unparseable"
    },
    {
      "file": "ASSETS/AI/AI.VIV.contents/assets/ai/trig1002.xml",
      "error": "unparseable"
    },
    {
      "file": "ASSETS/AI/AI.VIV.contents/assets/ai/trig1003.xml",
      "error": "unparseable"
    },
    {
      "file": "ASSETS/AI/AI.VIV.contents/assets/ai/trig1004.xml",
      "error": "unparseable"
    },
    {
      "file": "ASSETS/AI/AI.VIV.contents/assets/ai/trig1005.xml",
      "error": "unparseable"
    }
  ]
}
```
## Condition tests
- `OPPHEALTH_LESS` — 481
- `TIME_GREATER` — 391
- `MOMENTUM_GREATER` — 299
- `BLAZIN` — 283
- `ALWAYS` — 143
- `OPPBLAZIN` — 119
- `TARGET_CHANGE` — 119
- `TIME_LESS` — 117
- `ALLHEALTH_LESS` — 105
- `HEALTH_LESS` — 75
- `MOMENTUM_LESS` — 73
- `SUBIMMINENT` — 66
- `OPPWEAPON_USE` — 52
- `OPPSUBIMMINENT` — 43
- `OPPMOMENTUM_GREATER` — 30
- `OPPHEALTH_GREATER` — 11
- `FENCE` — 10
- `ALLMOMENTUM_GREATER` — 4
- `WINDOW` — 3
- `HEALTH_GREATER` — 3
- `OPPMOMENTUM_LESS` — 3
- `TRAIN` — 2
- `ALLMOMENTUM_LESS` — 2
- `2` — 1
- `TUTORIAL_HOUSE_B` — 1
- `TUTORIAL_HOUSE_A` — 1

## Behaviors
- `Aggressive Attack` — 348
- `Blazin Attack` — 280
- `Appeal to Blazin` — 233
- `Normal` — 152
- `Rescue Ally` — 108
- `Setup Sticky Grapple` — 103
- `Seek Weapon` — 81
- `Counter Attack` — 79
- `Cautious Attack` — 68
- `Target Change Low` — 65
- `Target Change Normal` — 49
- `Avoid` — 38
- `Setup Env. Grapple` — 38
- `Special Conditions` — 28
- `Use Hazard` — 20
- `Defend` — 19
- `Target Change High` — 5
- `Rescue` — 3
- `Tutorial Move A` — 1
- `Tutorial Move B` — 1
- `Tutorial Move C` — 1
- `2` — 1
- `Use Sticky Grapple` — 1
- `Tutorial Move E` — 1
- `Tutorial Move D` — 1

## Most common parameter values
### OPPHEALTH_LESS
- `20`: 415
- `10`: 25
- `30`: 23
- `40`: 5
- `25`: 2
- `35`: 2
- `90`: 2
- `15`: 1
- `60`: 1
- `80`: 1
- `68`: 1
- `5`: 1
### TIME_GREATER
- `150`: 368
- `60`: 5
- `300`: 4
- `90`: 3
- `31`: 2
- `149`: 2
- `100`: 1
- `180`: 1
- `30`: 1
- `45`: 1
- `61`: 1
- `120`: 1
### MOMENTUM_GREATER
- `99`: 223
- `90`: 19
- `80`: 16
- `96`: 10
- `65`: 7
- `25`: 7
- `85`: 6
- `81`: 3
- `61`: 2
- `50`: 2
- `60`: 1
- `40`: 1
### BLAZIN
- `0`: 282
- `-1`: 1
### ALWAYS
- `0`: 143
### OPPBLAZIN
- `0`: 118
- `1`: 1
### TARGET_CHANGE
- `0`: 119
### TIME_LESS
- `30`: 32
- `60`: 22
- `45`: 16
- `20`: 12
- `100`: 8
- `25`: 5
- `90`: 4
- `120`: 3
- `40`: 3
- `50`: 2
- `80`: 2
- `10`: 2
### ALLHEALTH_LESS
- `30`: 80
- `20`: 22
- `10`: 2
- `0`: 1
### HEALTH_LESS
- `20`: 44
- `30`: 21
- `40`: 4
- `10`: 2
- `15`: 2
- `31`: 1
- `49`: 1
### MOMENTUM_LESS
- `98`: 40
- `90`: 7
- `50`: 7
- `30`: 5
- `40`: 5
- `80`: 5
- `45`: 1
- `60`: 1
- `95`: 1
- `35`: 1
### SUBIMMINENT
- `0`: 66
### OPPWEAPON_USE
- `0`: 51
### OPPSUBIMMINENT
- `0`: 43
### OPPMOMENTUM_GREATER
- `90`: 18
- `80`: 5
- `85`: 3
- `95`: 1
- `70`: 1
- `87`: 1
- `75`: 1
### OPPHEALTH_GREATER
- `85`: 2
- `60`: 2
- `70`: 2
- `40`: 2
- `15`: 1
- `80`: 1
- `90`: 1
### FENCE
- `5`: 5
- `20`: 3
- `30`: 2
### ALLMOMENTUM_GREATER
- `90`: 3
- `91`: 1
### WINDOW
- `10`: 2
- `25`: 1
### HEALTH_GREATER
- `80`: 1
- `50`: 1
- `60`: 1
### OPPMOMENTUM_LESS
- `40`: 1
- `30`: 1
- `45`: 1
### TRAIN
- `0`: 2
### ALLMOMENTUM_LESS
- `30`: 2
### 2
- `Seek Weapon`: 1
### TUTORIAL_HOUSE_B
- `0`: 1
### TUTORIAL_HOUSE_A
- `0`: 1