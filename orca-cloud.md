Turn any photo, sketch, or AI-generated artwork into HueForge-style 3D filament paintings, 1-color line portraits, and minimalist standing photo gifts directly inside OrcaSlicer 2.5+ — now with built-in AI Photo Restyle and a 6-provider AI Art Studio.

![Orca Filament Painting Studio v1.3.0 — AI Photo Restyle & Beer-Lambert TD Relief](https://raw.githubusercontent.com/hdonin/orca-filament-painting-studio/main/img/banner1.png)

## What's New in v1.3.0

- **AI Photo Restyle (Img2Img Photo Optimization):** Cluttered backgrounds, harsh lighting, or busy details in real photos no longer ruin 3D prints. Pick a 3D-print-ready restyle preset for **Filament Painting (4-Tone High-Contrast Relief)**, **Line Portrait (Clean Studio Contrast)**, or **Line Art Stand (Minimalist Faceless Ink Lines)**, adjust Transform Strength, and transform your photo in one click — with an instant **Original** toggle to compare Before & After.
- **Built-In Multi-AI Art Studio (6 Providers):** Generate brand-new 3D-print-ready artwork from text prompts or restyle uploaded photos using **Cloudflare Workers AI** (`FLUX.1` for text-to-image + free `FLUX.2 Klein 4B` for Img2Img — 10,000 free neurons/day, no credit card), **Local Ollama** (`x/flux2-klein:4b`, 100% private on your GPU), **Google Gemini**, **OpenAI** (`gpt-image-1`), **Pollinations.ai**, or **Hugging Face**.
- **Native `Plugins → Configuration` Panel:** Save your AI provider keys, Local Ollama URL, **Auto-Save AI Art**, and **Custom Export Folder** directly in OrcaSlicer's native plugin settings — automatically shared between both tabs with instant confirmation.

![Before vs After AI Photo Restyle — Filament Painting & Line Art Stand](https://raw.githubusercontent.com/hdonin/orca-filament-painting-studio/main/img/banner2.png)

## 3-in-1 Photo & Filament Art Studio

- **Filament Painting (Beer-Lambert TD Optical Engine):** Simulates how light transmits through stacked translucent filament layers using real Transmission Distance (TD) values so your live 2D/3D preview matches the physical print. Includes HSV Auto-Match, Smart Swap Optimizer, zero-prime-tower `.3MF` export, frames, magnet recesses, and a built-in **TD Calibration Strip** generator.
- **Line Portrait (1-Color Wall Art):** Print photo-realistic wall art flat in a single filament with no AMS or swaps required. Choose from 5 modulated line styles (*Straight*, *Wavy*, *Zigzag*, *Arcs*, *Crosshatch*), 5 frame shapes (*Rectangle*, *Rounded*, *Circle*, *Arch*, *Heart*) with optional 5 mm hanging loop, printer bed auto-fit, and **3MF / STL / SVG** export (ready for laser cutters and Cricut/Silhouette).
- **Line Art Stand (Standing Gift):** Turn portraits, pets, or sketches into minimalist standing outline art with a matching slotted display base and custom **Engraved** or **Raised** message. Includes 100% offline contour extraction, automatic bridging for loose floating pieces, interactive **Draw & Erase** cleanup directly on the 2D preview, and **multi-part 3MF / Drawing STL / Base STL / SVG** export.

![3-in-1 Studio Modes & 6 AI Providers](https://raw.githubusercontent.com/hdonin/orca-filament-painting-studio/main/img/banner3.png)

## Built for Real Print Beds

- **Printer-Preserving `.3MF` Export:** Drops watertight (`0 open edges`) meshes straight onto your OrcaSlicer build plate while keeping your active printer, plate, and process presets intact.
- **100% Offline Core + Optional AI:** All optical TD simulation, contour extraction, mesh building, Undo/Redo, Zoom/Pan framing, and 3MF/STL/SVG exports run locally with zero external dependencies beyond `numpy`, `shapely`, and `contourpy`.
- **7 Languages & Adaptive Theme:** English, Português, Español, Deutsch, Français, 中文, and 日本語 with automatic Light/Dark theme support.

![Live Watertight Export on Anycubic Kobra 4 in OrcaSlicer](https://raw.githubusercontent.com/hdonin/orca-filament-painting-studio/main/img/banner4.png)

*Independent plugin by SevenLabs 3D — not affiliated with or endorsed by HueForge. HueForge is a trademark of its respective owner.*

---

Free & open-source (MIT). If this plugin saved you time or helped create a special gift, you can [Support SevenLabs 3D on Ko-fi](https://ko-fi.com/sevenlabs3d).
