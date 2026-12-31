# Orca Filament Painting Studio

Turn any photo, sketch, or AI-generated artwork into HueForge-style 3D filament paintings, 1-color line portraits, and minimalist standing photo gifts directly inside **OrcaSlicer 2.5+** — featuring a Beer-Lambert Transmission Distance (TD) optical engine, **AI Photo Restyle (Img2Img)**, and a **6-provider Multi-AI Art Studio**.

![Orca Filament Painting Studio v1.3.0 — Hero](img/banner1.png)

## Key Features

### 3-in-1 Studio Modes
- **Filament Painting (TD):** Realistic Beer-Lambert / Kubelka-Munk Transmission Distance color-blending simulation, HSV Auto-Match, Smart Swap Optimizer, built-in TD Calibration Strip generator, frames, shapes, magnet recesses, and zero-prime-tower `.3MF` export.
- **Line Portrait (1-Color Wall Art):** Single-filament flat wall art (no AMS needed) with 5 modulated line styles (*Straight*, *Wavy*, *Zigzag*, *Arcs*, *Crosshatch*), 5 frame shapes, optional hanging loop, printer bed auto-fit, and `3MF` / `STL` / `SVG` export.
- **Line Art Stand (Standing Gift):** Minimalist standing outline portraits with a slotted display base and custom engraved or raised message, automatic bridging for loose floating parts, interactive 2D Draw & Erase cleanup, and multi-part `3MF` / `Drawing STL` / `Base STL` / `SVG` export.

![Before vs After AI Photo Restyle](img/banner2.png)

### AI Photo Restyle (Img2Img) & Multi-AI Art Studio
Clean up cluttered backgrounds in real photos or generate original 3D-print-ready artwork right inside OrcaSlicer:
- **Cloudflare Workers AI (Free Tier — Recommended):** 10,000 free neurons/day with no credit card required. Uses `@cf/black-forest-labs/flux-1-schnell` for Text-to-Image and `@cf/black-forest-labs/flux-2-klein-4b` for Img2Img Photo Restyle.
- **Local Ollama (100% Private & Offline):** Run `ollama pull x/flux2-klein:4b` locally on your own GPU for both Text-to-Image and Img2Img Photo Restyle.
- **Also Supported:** Google Gemini, OpenAI (`gpt-image-1`), Pollinations.ai, and Hugging Face.

![3-in-1 Studio Modes & AI Providers](img/banner3.png)

## Quick Setup (Free Cloudflare Workers AI)
1. Open **OrcaSlicer → Plugins → Orca Filament Painting Studio → Configuration**.
2. Create a free Cloudflare account, copy your **Account ID** and a **Workers AI API Token**.
3. Paste them into the Cloudflare fields and click **Save**.
4. Optionally enable **Auto-Save AI Art** and choose a **Custom Export Folder**.

![Live Watertight Export in OrcaSlicer](img/banner4.png)

## Technical Notes
- **PEP 723 Dependencies:** `numpy`, `shapely`, `contourpy` (Python `>= 3.12`).
- **Printer-Preserving `.3MF`:** Keeps your active OrcaSlicer printer, plate, and process profiles intact while mapping multi-part extruders cleanly (`0 open edges`).
- **7 Languages:** English, Português, Español, Deutsch, Français, 中文, and 日本語.

*Independent plugin by SevenLabs 3D — not affiliated with or endorsed by HueForge. HueForge is a trademark of its respective owner.*

## Support

Free & open-source under the MIT License. If this plugin helps your 3D printing workflow, you can [Support SevenLabs 3D on Ko-fi](https://ko-fi.com/sevenlabs3d).
