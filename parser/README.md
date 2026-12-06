# Patched r6-dissect Replay Parser

Credit: This parser is based on the open-source [redraskal/r6-dissect](https://github.com/redraskal/r6-dissect) project (v0.24.0, MIT License, see `r6-dissect-src/LICENSE`).

All files inside `r6-dissect-src/` are unmodified from `redraskal/r6-dissect` v0.24.0 **except for the 6 files listed below**, which were modified with the help of Google Antigravity (Gemini) and recompiled so the parser could read 2026 Esports World Cup `.rec` replays.

## Files Modified From Original r6-dissect v0.24.0

| Modified File | What Was Changed |
| :--- | :--- |
| [`dissect/map_string.go`](r6-dissect-src/dissect/map_string.go) | Added updated Year 10/11 map IDs for Fortress and Consulate so matches did not parse as Unknown. |
| [`dissect/header.go`](r6-dissect-src/dissect/header.go) | Added newer operator IDs (Denari, Solid Snake, Noor), `swapID` field, and safe role checks. |
| [`dissect/operator_string.go`](r6-dissect-src/dissect/operator_string.go) | Added operator display names for Denari, Solid Snake and Noor. |
| [`dissect/operator_roles.go`](r6-dissect-src/dissect/operator_roles.go) | Added Attack/Defense role mappings for newer operators and removed crash/panic on unknown IDs. |
| [`dissect/player.go`](r6-dissect-src/dissect/player.go) | Updated 4-byte `swapID` extraction so prep-phase attacker operator swaps map to the correct player. |
| [`dissect/time.go`](r6-dissect-src/dissect/time.go) | Restored `WinCondition` output (`Time`, `KilledOpponents`, `DefusedBomb`, `DisabledDefuser`) on newer replay versions so true time-out rounds could be separated from 0:00 final-kill clock freezes. |

## Folder Contents
- `r6-dissect`: Recompiled patched binary for macOS.
- `r6-dissect-linux-amd64`: Recompiled patched binary for Linux.
- `r6-dissect-src/`: Full compilable Go source (including original `LICENSE` and the 6 modified files above).
- `build_snapshots.py`: Python script that runs `r6-dissect` over a folder of `.rec` files, filters aborted rounds, fixes the 0:00 final-kill clock freeze, and writes `data/round_timeline_states_clean.csv`.

## Usage
```bash
# Parse a single .rec replay to JSON
./r6-dissect path/to/round.rec > round.json

# Rebuild data/round_timeline_states_clean.csv from a folder of .rec files
python3 build_snapshots.py /path/to/replays_folder
```
