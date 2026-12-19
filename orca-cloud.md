# Orca Filament Painting Studio v1.0.0

**100% Offline TD-Based Color-Blending Relief & Filament Painting Studio for OrcaSlicer 2.5+** (by **@sevenlabs3d**)

Turn photos, illustrations, and transparent PNG logos into layered multicolor 3D filament paintings using real **Beer-Lambert Transmission Distance (TD)** optical blending — with only **1 filament swap per color** (works on AMS/MMU and single-extruder printers via `M600` pause).

## Key Features
- **Beer-Lambert TD Optical Engine**: Stack `2` to `8` filaments from bottom to top with custom Hex colors, Transmission Distance (`0.2` to `20 mm`), and exact swap layers, plus 18 built-in filament presets (Bambu PLA Basic/Matte, Sunlu, eSUN) and a live simulated TD gradient bar.
- **4 Color-Mapping Modes & 1-Click Auto-Optimize**: Choose between `Smart Color Match`, `Luminance TD Blend`, `Color Pop Accent`, and `Poster / Comic Relief`, or click **Auto-Optimize** to automatically sort filaments by luminance and compute optimal swap layers from your image histogram.
- **4 Finishing Shapes + Back Magnet Pocket**: Export as a `Gallery Framed Plate`, `Flat Rectangular`, `Circular Medallion`, or automatic `PNG Alpha Cutout` (with optional `10x2 mm` recessed back magnet pocket) — mathematically guaranteed watertight (`0 open edges`).
- **1-Click TD Calibration Strip**: Switch to **TD Calibration Strip** mode to generate a fast 10-step stepped test card and measure the real Transmission Distance of any filament roll.
- **Live Split View & Exact Swap Recipe**: Real-time Beer-Lambert optical preview (with Original toggle) beside an interactive 3D relief orbit viewport, `.3MF` (with embedded `Metadata/swap_instructions.txt`) and `.STL` export, 1-click **Copy Swap Recipe**, and 7 UI languages (`EN, PT, ES, DE, FR, ZH, JA`).
