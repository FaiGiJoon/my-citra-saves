# Universal Emulator Save Database & Save Manager

A universal database repository and CLI management tool for organizing, validating, and sharing game save files across emulators and gaming platforms.

## Overview

This repository provides a standardized database structure (`database.json`) and CLI tool (`save_manager.py`) to manage save files across all major video game consoles and emulators.

### Supported Platforms & Emulators

| Platform | Code | Supported Emulators / Formats |
| :--- | :--- | :--- |
| **Nintendo 3DS** | `3ds` | Citra, Lime3DS, Azahar, Panda3DS, CheckPoint (`main`, `sdata`) |
| **Nintendo Switch** | `switch` | Yuzu, Ryujinx, Suyu, Sudachi, JKSV |
| **Nintendo DS** | `nds` | DeSmuME, melonDS, NO$GBA (`.sav`, `.dsv`) |
| **Game Boy Advance** | `gba` | mGBA, VBA-M, RetroArch mgba core (`.sav`, `.srm`) |
| **Game Boy / Color** | `gb`, `gbc` | SameBoy, Gambatte, RetroArch (`.sav`, `.srm`) |
| **SNES / NES** | `snes`, `nes` | Snes9x, bsnes, Mesen, FCEUX, RetroArch (`.srm`, `.sav`) |
| **Nintendo 64** | `n64` | Project64, Mupen64Plus, RetroArch (`.eep`, `.fla`, `.sra`, `.mpk`) |
| **GameCube / Wii** | `gamecube`, `wii` | Dolphin (`.gcp`, `.raw`, GCI files) |
| **PlayStation 1** | `ps1` | DuckStation, PCSX-Reloaded, RetroArch (`.mcd`, `.mcb`, `.srm`) |
| **PlayStation 2** | `ps2` | PCSX2 (`.ps2`, Memory Card `.MCD`) |
| **PlayStation Portable**| `psp` | PPSSPP (`PARAM.SFO` / Save data folders) |
| **PC** | `pc` | Native PC / Steam save folders |

---

## Directory Structure

```text
.
├── database.json        # Central catalog indexing all save entries with hashes & metadata
├── save_manager.py      # Universal CLI tool to list, search, validate, add, import & export saves
├── test_save_manager.py # Test suite for save_manager.py CLI
├── <TitleID>/           # Directory named after Title ID or Game Code containing raw save file(s)
│   └── main             # Save data file (e.g., 0004000000055D00/main for Pokémon X)
└── README.md            # Repository documentation
```

---

## CLI Tool (`save_manager.py`) Usage

### 1. List and Search Saves
List all save entries in the database or filter by platform / search term:
```bash
# List all saves
python3 save_manager.py list

# Filter by platform
python3 save_manager.py list --platform 3ds

# Search by title ID or game name
python3 save_manager.py list --query "Pokémon"
```

### 2. View Save Information
Get detailed metadata, checksums, and compatibility details for a game:
```bash
python3 save_manager.py info 0004000000055D00
```

### 3. Validate Database Integrity
Verify that save files exist on disk and that SHA-256 / MD5 checksums match `database.json`:
```bash
python3 save_manager.py validate
```

### 4. Add a New Save Entry
Register a new save file into `database.json` with auto-calculated file size and hashes:
```bash
python3 save_manager.py add \
  --id "SLUS-00001" \
  --title "Tekken 3" \
  --file-path "SLUS-00001/mcd001.mcd" \
  --platform-code "ps1" \
  --platform "PlayStation" \
  --region "USA" \
  --emulators "DuckStation,PCSX-Reloaded,RetroArch" \
  --notes "Memory card file containing 100% unlocked save"
```

### 5. Export Save File
Export a save file to an emulator's save directory:
```bash
python3 save_manager.py export 0004000000055D00 ~/.config/citra-emu/sdmc/Nintendo3DS/00000000000000000000000000000000/00000000000000000000000000000000/title/00040000/00055d00/data/00000001/
```

### 6. Import Save File
Import an updated save file into the database, recalculating checksums automatically:
```bash
python3 save_manager.py import 0004000000055D00 /path/to/updated/main
```

---

## Emulator Compatibility & Conversion Guide

- **RetroArch (`.srm`) vs Standalone Emulators (`.sav`)**:
  - Most Libretro cores use `.srm` files. In many cases (e.g. GBA, SNES, NDS), renaming `.sav` to `.srm` or vice-versa is sufficient.
- **Nintendo 3DS (`main`)**:
  - Citra/Lime3DS saves reside in `sdmc/.../title/<title_id_low>/<title_id_high>/data/00000001/main`.
  - CheckPoint on 3DS hardware uses the exact same `main` binary save file.
- **Nintendo Switch**:
  - Yuzu/Ryujinx saves can be exported/imported directly from the right-click menu ("Open Save Data Location").
