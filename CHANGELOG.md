# Changelog

## v1.3.0 (2026-12-31)
- Added **AI Photo Restyle (Img2Img)** to optimize real photos for 3D printing in one click: remove cluttered backgrounds and restyle photos with mode-specific presets for **Filament Painting (4-Tone High-Contrast Relief)**, **Line Portrait (Clean Studio Contrast)**, and **Line Art Stand (Minimalist Faceless Ink Lines)**, including an adjustable Transform Strength slider and instant **Original** toggle.
- Added **Multi-AI Art Studio** supporting 6 image providers: **Cloudflare Workers AI** (free `FLUX.1` Text-to-Image + free `FLUX.2 Klein 4B` Img2Img), **Local Ollama** (`x/flux2-klein:4b`), **Google Gemini**, **OpenAI** (`gpt-image-1`), **Pollinations.ai**, and **Hugging Face**.
- Added native **Plugins → Configuration** settings panel inside OrcaSlicer to save API keys, Local Ollama endpoint, **Auto-Save AI Art**, and a **Custom Export Folder** with instant save confirmation.
- Automatically switches **Line Art Stand** extraction mode to *Line Drawing / Sketch* after AI restyling for clean, ready-to-print outlines.
- Added full 7-language translation coverage across all new AI Art Studio and AI Photo Restyle controls.

## v1.2.0 (2026-12-23)
- Added **Line Portrait (1-Color Wall Art)** mode: turn any photo into single-color parallel-line wall art that prints flat with no AMS or filament swaps, with 5 line styles (Straight, Wavy, Zigzag, Arcs, Crosshatch), 5 frame shapes (Rectangle, Rounded, Circle/Oval, Arch, Heart), optional hanging loop, printer bed auto-fit, dark-wall shading flip, and 3MF, STL, and laser/Cricut SVG export.
- Added **Line Art Stand (Standing Gift)** mode: create minimalist standing outline portraits with a matching slotted display base and custom engraved or raised message, automatic bridging for loose floating parts, interactive Draw and Erase cleanup right on the 2D preview, 3D assembled stand preview, and multi-part 3MF, Drawing STL, Base STL, and SVG export.
- Added **Zoom & Pan framing** across all studio modes so you can frame faces tightly without editing photos outside OrcaSlicer.
- Added **Undo / Redo (`Ctrl+Z` / `Ctrl+Y`)** and automatic session saving so your settings and filament stack stay intact between runs.

## v1.1.0 (2026-12-22)
- **UX 2.0 Quick Mode:** Streamlined the sidebar so Artwork, Presets, and Filament TD Stack are immediately accessible, with Geometry and Tone controls neatly collapsed in an Advanced accordion.
- **Live OrcaSlicer Preset Sync in `.3MF` Export:** Exported `.3MF` files now preserve your active OrcaSlicer printer and process presets while automatically mapping filament colors, and fixed a duplicate resource ID in multi-part `.3MF` assemblies.
- **Adaptive Light & Dark Theme:** Full Light and Dark theme contrast across sidebars, secondary cards, buttons, and danger actions.
- **Zero Permission Pop-ups:** Streamlined internal module loading for smooth, prompt-free in-memory `.3MF` and `.STL` generation.

## v1.0.0 (2026-12-19)
- Initial release of Orca Filament Painting Studio for OrcaSlicer 2.5+.
