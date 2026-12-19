# Orca Filament Painting Studio (`v1.0.0`)

**100% Offline TD-Based Color-Blending Relief & Filament Painting Studio for OrcaSlicer 2.5+** — crafted by **SevenLabs 3D (`@sevenlabs3d`)**.

## Highlights
- **Beer-Lambert Optical TD Blending**: Stack `2` to `8` filaments with per-roll Transmission Distance (`TD mm`) and exact layer swaps (`AMS` or single-extruder `M600` pause).
- **4 Mapping Modes + Auto-Optimize**: `Smart Color Match`, `Luminance TD Blend`, `Color Pop Accent`, and `Poster / Comic Relief` + 1-click histogram-based swap optimizer.
- **4 Shapes + Magnet Pocket + TD Calibration Strip**: Framed Plate, Flat Rect, Circular Medallion, PNG Alpha Cutout, optional `10x2 mm` back magnet pocket, and a 10-step TD Calibration Strip generator.
- **Watertight & Strictly Low-Risk**: `86.2 KiB` single-file plugin, 100% offline, `0 open edges` verified across all 7 tests, dark-mode Ultrawide UI in 7 languages.

## Installation
1. Download `orca_filament_painting_studio_any.py` from Releases (or install directly from **Orca Cloud**).
2. In **OrcaSlicer 2.5+**, open **Plugins -> Install Plugin** and select `orca_filament_painting_studio_any.py`.
3. Open **Orca Filament Painting Studio** from the Plugins menu.

## Local Self-Test
```bash
python3 -m py_compile orca_filament_painting_studio_any.py
python3 orca_filament_painting_studio_any.py
```

## License
MIT License — see `LICENSE`.
