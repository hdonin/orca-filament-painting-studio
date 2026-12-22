# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy"]
# [tool.orcaslicer.plugin]
# name = "Orca Filament Painting Studio"
# description = "100% offline Beer-Lambert TD color-blending filament painting & relief studio for OrcaSlicer 2.5+: stack 2-8 filaments with per-roll Transmission Distance, live optical preview + 3D orbit viewport, 4 mapping modes + 1-click Auto-Optimize, 4 shapes + back magnet pocket, 1-click TD Calibration Strip, and watertight 0-open-edge 3MF/STL export."
# author = "sevenlabs3d"
# version = "1.1.0"
# ///
# -*- coding: utf-8 -*-
"""
Orca Filament Painting Studio v1.1.0
100% Offline TD-Based Color-Blending Relief & Filament Painting Studio for OrcaSlicer 2.5+
Author: SevenLabs 3D (@sevenlabs3d)
License: MIT
"""

from __future__ import annotations

import base64
import io
import json
import math
import re
import struct
import time
import copy  # noqa: F401 (preload for audit-hook-free runtime)
import encodings.cp437  # noqa: F401 (preload for audit-hook-free ZIP/3MF)
import xml.etree.ElementTree  # noqa: F401 (preload for audit-hook-free XML)
import zipfile
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import zlib

try:
    import orca  # type: ignore
except Exception:
    orca = None

PLUGIN_ID = "orca_filament_painting_studio"
PLUGIN_NAME = "Orca Filament Painting Studio"
PLUGIN_VERSION = "1.1.0"
PLUGIN_AUTHOR = "SevenLabs 3D (@sevenlabs3d)"

# ---------------------------------------------------------------------------
# Filament TD Preset Library (Empirical Transmission Distance in mm)
# ---------------------------------------------------------------------------
FILAMENT_LIBRARY: List[Dict[str, Any]] = [
    {"id": "bambu_black", "name": "Bambu PLA Basic Black", "hex": "#141416", "td": 0.6},
    {"id": "bambu_charcoal", "name": "Bambu PLA Matte Charcoal", "hex": "#2A2C30", "td": 0.8},
    {"id": "bambu_navy", "name": "Bambu PLA Basic Blue Grey", "hex": "#23395B", "td": 1.8},
    {"id": "bambu_blue", "name": "Bambu PLA Basic Blue", "hex": "#1B64B0", "td": 3.0},
    {"id": "bambu_sky_blue", "name": "Bambu PLA Matte Ice Blue", "hex": "#49A6F5", "td": 3.4},
    {"id": "bambu_cyan", "name": "Bambu PLA Basic Cyan", "hex": "#00A6D6", "td": 3.8},
    {"id": "bambu_purple", "name": "Bambu PLA Basic Purple", "hex": "#5E3A8C", "td": 2.4},
    {"id": "bambu_lavender", "name": "Bambu PLA Matte Lilac Purple", "hex": "#9B7AD6", "td": 3.2},
    {"id": "bambu_magenta", "name": "Bambu PLA Basic Magenta", "hex": "#D92B7A", "td": 3.2},
    {"id": "bambu_pink", "name": "Bambu PLA Matte Sakura Pink", "hex": "#F26CA7", "td": 3.4},
    {"id": "bambu_red", "name": "Bambu PLA Basic Red", "hex": "#C82333", "td": 3.8},
    {"id": "bambu_crimson", "name": "Bambu PLA Matte Dark Red", "hex": "#8B1E2B", "td": 2.0},
    {"id": "bambu_brown", "name": "Bambu PLA Matte Dark Brown", "hex": "#6E4735", "td": 1.8},
    {"id": "bambu_orange", "name": "Bambu PLA Basic Orange", "hex": "#F06A1A", "td": 4.8},
    {"id": "bambu_yellow", "name": "Bambu PLA Basic Yellow", "hex": "#F7D038", "td": 4.8},
    {"id": "bambu_lemon", "name": "Bambu PLA Matte Lemon Yellow", "hex": "#FCE055", "td": 3.6},
    {"id": "bambu_green", "name": "Bambu PLA Basic Bambu Green", "hex": "#1E8E5A", "td": 3.2},
    {"id": "bambu_lime", "name": "Bambu PLA Matte Apple Green", "hex": "#7AC74F", "td": 3.5},
    {"id": "bambu_gray", "name": "Bambu PLA Basic Gray", "hex": "#7D848D", "td": 2.4},
    {"id": "bambu_beige", "name": "Bambu PLA Matte Desert Tan", "hex": "#D4B483", "td": 3.4},
    {"id": "bambu_ivory", "name": "Bambu PLA Matte Ivory White", "hex": "#F8F6F0", "td": 2.6},
    {"id": "bambu_white", "name": "Bambu PLA Basic Jade White", "hex": "#FFFFFF", "td": 4.8},
    {"id": "sunlu_black", "name": "Sunlu PLA+ Black", "hex": "#121212", "td": 0.5},
    {"id": "sunlu_white", "name": "Sunlu PLA+ White", "hex": "#FAFAFA", "td": 5.0},
    {"id": "esun_warm_white", "name": "eSUN PLA+ Warm White", "hex": "#F5EAD6", "td": 4.2},
]

# 1-Click Starter Recipes (Demo Art + Curated TD Stack)
PRESETS: Dict[str, Dict[str, Any]] = {
    "sunset_mountain": {
        "name": "Sunset Peaks (5-Color Warm)",
        "demo_art": "sunset_mountain",
        "map_mode": "color_match",
        "shape_mode": "framed",
        "width_mm": 150.0,
        "base_layer_h": 0.16,
        "layer_h": 0.08,
        "min_layers": 4,
        "max_layers": 26,
        "filaments": [
            {"name": "PLA Black", "hex": "#161618", "td": 0.6, "swap_layer": 1},
            {"name": "PLA Deep Navy", "hex": "#23395B", "td": 1.8, "swap_layer": 6},
            {"name": "PLA Crimson Red", "hex": "#C82333", "td": 4.2, "swap_layer": 11},
            {"name": "PLA Bright Orange", "hex": "#F06A1A", "td": 5.5, "swap_layer": 16},
            {"name": "PLA Jade White", "hex": "#FFFFFF", "td": 5.5, "swap_layer": 21},
        ],
    },
    "cyber_wolf": {
        "name": "Cyber Neon Wolf (4-Color Cool)",
        "demo_art": "cyber_wolf",
        "map_mode": "luminance",
        "shape_mode": "framed",
        "width_mm": 150.0,
        "base_layer_h": 0.16,
        "layer_h": 0.08,
        "min_layers": 4,
        "max_layers": 24,
        "filaments": [
            {"name": "PLA Black", "hex": "#161618", "td": 0.6, "swap_layer": 1},
            {"name": "PLA Royal Purple", "hex": "#5E3A8C", "td": 2.4, "swap_layer": 7},
            {"name": "PLA Electric Cyan", "hex": "#00A6D6", "td": 4.0, "swap_layer": 13},
            {"name": "PLA Jade White", "hex": "#FFFFFF", "td": 5.5, "swap_layer": 19},
        ],
    },
    "great_wave": {
        "name": "Indigo Wave (4-Color Classic)",
        "demo_art": "great_wave",
        "map_mode": "luminance",
        "shape_mode": "rect",
        "width_mm": 160.0,
        "base_layer_h": 0.16,
        "layer_h": 0.08,
        "min_layers": 4,
        "max_layers": 24,
        "filaments": [
            {"name": "PLA Black", "hex": "#161618", "td": 0.6, "swap_layer": 1},
            {"name": "PLA Prussian Blue", "hex": "#1B4B8A", "td": 2.2, "swap_layer": 7},
            {"name": "PLA Ocean Teal", "hex": "#2E9CCA", "td": 3.8, "swap_layer": 13},
            {"name": "PLA Ivory White", "hex": "#F3EFE6", "td": 4.5, "swap_layer": 18},
        ],
    },
    "portrait_sepia": {
        "name": "Chiaroscuro Portrait (4-Color Sepia)",
        "demo_art": "portrait_study",
        "map_mode": "luminance",
        "shape_mode": "circle",
        "width_mm": 140.0,
        "base_layer_h": 0.16,
        "layer_h": 0.08,
        "min_layers": 4,
        "max_layers": 24,
        "filaments": [
            {"name": "PLA Charcoal", "hex": "#1E1B18", "td": 0.7, "swap_layer": 1},
            {"name": "PLA Terracotta", "hex": "#8F4A32", "td": 2.6, "swap_layer": 7},
            {"name": "PLA Desert Tan", "hex": "#D4B483", "td": 3.8, "swap_layer": 13},
            {"name": "PLA Warm White", "hex": "#FAF3E6", "td": 5.0, "swap_layer": 19},
        ],
    },
    "color_pop_red": {
        "name": "Noir Red Pop (4-Color Accent)",
        "demo_art": "sunset_mountain",
        "map_mode": "color_pop",
        "shape_mode": "framed",
        "width_mm": 150.0,
        "base_layer_h": 0.16,
        "layer_h": 0.08,
        "min_layers": 4,
        "max_layers": 24,
        "filaments": [
            {"name": "PLA Black", "hex": "#141416", "td": 0.5, "swap_layer": 1},
            {"name": "PLA Crimson Red", "hex": "#D62828", "td": 3.8, "swap_layer": 7},
            {"name": "PLA Medium Gray", "hex": "#888E96", "td": 2.6, "swap_layer": 13},
            {"name": "PLA Jade White", "hex": "#FFFFFF", "td": 5.5, "swap_layer": 18},
        ],
    },
}


# ---------------------------------------------------------------------------
# Color & Optical Beer-Lambert TD Math
# ---------------------------------------------------------------------------
def hex_to_rgb(hex_str: str) -> Tuple[int, int, int]:
    s = (hex_str or "#FFFFFF").strip().lstrip("#")
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    if len(s) != 6:
        return (255, 255, 255)
    try:
        return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
    except ValueError:
        return (255, 255, 255)


def sanitize_filaments(raw_filaments: Any, max_layers: int) -> List[Dict[str, Any]]:
    if not isinstance(raw_filaments, list) or len(raw_filaments) < 2:
        raw_filaments = PRESETS["sunset_mountain"]["filaments"]
    cleaned: List[Dict[str, Any]] = []
    for idx, f in enumerate(raw_filaments[:8]):
        if not isinstance(f, dict):
            continue
        name = str(f.get("name") or f"Filament {idx + 1}")[:48]
        hx = str(f.get("hex") or "#FFFFFF").strip()
        if not hx.startswith("#"):
            hx = "#" + hx
        td = max(0.2, min(20.0, float(f.get("td", 3.0))))
        sw = int(f.get("swap_layer", 1 if idx == 0 else idx * 4 + 1))
        sw = max(1, min(max_layers, sw))
        cleaned.append({"name": name, "hex": hx, "td": round(td, 2), "swap_layer": sw})
    if len(cleaned) < 2:
        cleaned = [
            {"name": "PLA Black", "hex": "#161618", "td": 0.6, "swap_layer": 1},
            {"name": "PLA White", "hex": "#FFFFFF", "td": 5.5, "swap_layer": max(2, max_layers // 2)},
        ]
    # Keep first filament anchored at layer 1 and sort remaining by swap_layer
    cleaned[0]["swap_layer"] = 1
    rest = sorted(cleaned[1:], key=lambda x: x["swap_layer"])
    # Ensure strictly increasing swap layers where possible
    prev = 1
    for item in rest:
        if item["swap_layer"] <= prev:
            item["swap_layer"] = min(max_layers, prev + 1)
        prev = item["swap_layer"]
    return [cleaned[0]] + rest


def compute_td_palette_lut(
    filaments: List[Dict[str, Any]],
    base_layer_h: float,
    layer_h: float,
    max_layers: int,
) -> Tuple[np.ndarray, List[int]]:
    """
    Simulate Beer-Lambert optical color blending layer-by-layer.
    Returns:
      lut: float32 array of shape (max_layers + 1, 3) in [0, 255]
           lut[L] = perceived RGB color when print height reaches layer L.
      layer_fil_idx: list of length (max_layers + 1) giving active filament index at layer L.
    """
    fils = sanitize_filaments(filaments, max_layers)
    rgb_list = np.array([hex_to_rgb(f["hex"]) for f in fils], dtype=np.float32)
    td_list = np.array([float(f["td"]) for f in fils], dtype=np.float32)
    swaps = [int(f["swap_layer"]) for f in fils]

    lut = np.zeros((max_layers + 1, 3), dtype=np.float32)
    layer_fil_idx = [0] * (max_layers + 1)

    # Layer 0 (empty / base color reference)
    lut[0] = rgb_list[0]
    current_rgb = rgb_list[0].copy()

    # Two-way reflected Kubelka-Munk / Beer-Lambert optical model (front-lit filament painting).
    # Light travels down through the filament layer and reflects back out (2x path = ~9.2 / TD)
    # plus diffuse surface back-scattering proportional to pigment reflectance (white/bright PLA).
    k_reflect = 9.0

    for layer in range(1, max_layers + 1):
        f_idx = 0
        for i in range(len(swaps)):
            if layer >= swaps[i]:
                f_idx = i
        layer_fil_idx[layer] = f_idx

        if layer == 1:
            current_rgb = rgb_list[f_idx].copy()
        else:
            dz = layer_h
            td = max(0.15, float(td_list[f_idx]))
            f_rgb = rgb_list[f_idx]
            f_lum = (0.299 * f_rgb[0] + 0.587 * f_rgb[1] + 0.114 * f_rgb[2]) / 255.0
            # Two-way Beer-Lambert absorption + diffuse pigment back-scattering
            alpha_bl = 1.0 - math.exp(-k_reflect * dz / td)
            scatter = (0.14 * (f_lum ** 1.6)) * min(1.5, dz / 0.08)
            alpha = 1.0 - (1.0 - alpha_bl) * (1.0 - scatter)
            alpha = max(0.04, min(1.0, alpha))
            # Blend in sRGB gamma-2.2 linear light space
            cur_lin = np.power(np.clip(current_rgb / 255.0, 0.0, 1.0), 2.2)
            new_lin = np.power(np.clip(f_rgb / 255.0, 0.0, 1.0), 2.2)
            out_lin = (1.0 - alpha) * cur_lin + alpha * new_lin
            current_rgb = np.clip(np.power(np.clip(out_lin, 0.0, 1.0), 1.0 / 2.2) * 255.0, 0.0, 255.0)

        lut[layer] = current_rgb

    return lut, layer_fil_idx


# ---------------------------------------------------------------------------
# Pure-Python Zlib PNG Encoder & Pure-NumPy Image Processing (Zero 'open' hooks)
# ---------------------------------------------------------------------------
def _encode_rgba_png_data_url(rgba: np.ndarray) -> str:
    """Encodes (H, W, 4) uint8 array to data:image/png;base64 using only zlib+struct (0 file I/O)."""
    h, w, _ = rgba.shape
    raw_rows = b"".join(b"\x00" + rgba[r].tobytes() for r in range(h))
    comp = zlib.compress(raw_rows, level=6)

    def _chunk(ctype: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(ctype + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + ctype + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", comp) + _chunk(b"IEND", b"")
    return "data:image/png;base64," + base64.b64encode(png).decode("ascii")


def _np_resize_rgba(rgba: np.ndarray, nw: int, nh: int) -> np.ndarray:
    """Fast vectorized bilinear resize on (H, W, 4) float32/uint8 array."""
    oh, ow = rgba.shape[:2]
    if oh == nh and ow == nw:
        return rgba.astype(np.float32)
    arr = rgba.astype(np.float32)
    y = np.linspace(0, oh - 1, nh, dtype=np.float32)
    x = np.linspace(0, ow - 1, nw, dtype=np.float32)
    y0 = np.floor(y).astype(np.int32)
    x0 = np.floor(x).astype(np.int32)
    y1 = np.minimum(y0 + 1, oh - 1)
    x1 = np.minimum(x0 + 1, ow - 1)
    wy = (y - y0)[:, None, None]
    wx = (x - x0)[None, :, None]
    top = arr[y0][:, x0] * (1.0 - wx) + arr[y0][:, x1] * wx
    bot = arr[y1][:, x0] * (1.0 - wx) + arr[y1][:, x1] * wx
    return top * (1.0 - wy) + bot * wy


def _np_box_blur_3x3(arr: np.ndarray, passes: int = 1) -> np.ndarray:
    """Fast pure-NumPy 3x3 smoothing filter (works on 2D or 3D arrays)."""
    out = arr.astype(np.float32)
    for _ in range(max(0, passes)):
        if out.ndim == 3:
            p = np.pad(out, ((1, 1), (1, 1), (0, 0)), mode="edge")
        else:
            p = np.pad(out, ((1, 1), (1, 1)), mode="edge")
        out = (
            p[:-2, :-2] + p[:-2, 1:-1] + p[:-2, 2:]
            + p[1:-1, :-2] + p[1:-1, 1:-1] + p[1:-1, 2:]
            + p[2:, :-2] + p[2:, 1:-1] + p[2:, 2:]
        ) / 9.0
    return out


# ---------------------------------------------------------------------------
# Procedural Demo Artworks (100% Pure-NumPy, Offline, High-Contrast)
# ---------------------------------------------------------------------------
def generate_demo_artwork(name: str, size: int = 240) -> np.ndarray:
    w, h = size, size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u = xx / max(1, w - 1)
    v = yy / max(1, h - 1)
    arr = np.zeros((h, w, 4), dtype=np.uint8)
    arr[..., 3] = 255

    if name == "cyber_wolf":
        dist = np.sqrt((u - 0.5) ** 2 + (v - 0.48) ** 2)
        glow = np.clip(1.0 - dist * 1.45, 0.0, 1.0)
        arr[..., 0] = np.clip(18 + glow * 95, 0, 255).astype(np.uint8)
        arr[..., 1] = np.clip(16 + glow * 45 + (glow ** 2) * 140, 0, 255).astype(np.uint8)
        arr[..., 2] = np.clip(30 + glow * 160 + (glow ** 2) * 65, 0, 255).astype(np.uint8)
        # Outer neon ring
        ring = np.abs(dist - 0.36) < 0.015
        arr[ring, :3] = [0, 215, 245]
        # Geometric wolf ears + face + snout + glowing eyes
        ax = np.abs(u - 0.5)
        ears = (v >= 0.16) & (v <= 0.42) & (ax >= 0.10) & (ax <= 0.25 - (0.42 - v) * 0.45)
        face = (ax / 0.24) ** 2 + ((v - 0.50) / 0.26) ** 2 <= 1.0
        snout = (ax / 0.12) ** 2 + ((v - 0.65) / 0.15) ** 2 <= 1.0
        eyes = (((ax - 0.10) / 0.045) ** 2 + ((v - 0.46) / 0.022) ** 2) <= 1.0
        arr[ears, :3] = [115, 65, 175]
        arr[face, :3] = [65, 130, 215]
        arr[snout, :3] = [215, 245, 255]
        arr[eyes, :3] = [255, 255, 255]
        return arr

    if name == "great_wave":
        sky = np.clip(1.0 - v * 0.45, 0.5, 1.0)
        arr[..., 0] = (238 * sky).astype(np.uint8)
        arr[..., 1] = (230 * sky).astype(np.uint8)
        arr[..., 2] = (212 * sky).astype(np.uint8)
        # Moon disc
        moon = ((u - 0.74) ** 2 + (v - 0.24) ** 2) <= (0.10 ** 2)
        arr[moon, :3] = [255, 252, 245]
        # Distant Fuji peak
        fuji = (v >= 0.46 + np.abs(u - 0.68) * 1.15) & (v <= 0.74)
        snow = fuji & (v <= 0.54 + 0.015 * np.sin(u * 45.0))
        arr[fuji, :3] = [30, 68, 122]
        arr[snow, :3] = [248, 245, 238]
        # Sweeping wave layers with bright foam crests
        for idx, (amp, base_y, phase, col) in enumerate([
            (0.18, 0.60, 0.2, [22, 56, 108]),
            (0.14, 0.71, 1.3, [42, 138, 188]),
            (0.10, 0.83, 2.4, [18, 34, 62]),
        ]):
            crest = base_y - (np.sin(u * 5.2 + phase) * amp + np.exp(-((u - 0.34) / 0.18) ** 2) * (0.24 if idx == 0 else 0.10))
            wave_m = v >= crest
            foam_m = np.abs(v - crest) < 0.018
            arr[wave_m, :3] = col
            arr[foam_m, :3] = [246, 244, 236]
        return arr

    if name == "portrait_study":
        d_bg = np.sqrt((u - 0.5) ** 2 + (v - 0.44) ** 2)
        bg = np.clip(0.32 - d_bg * 0.42, 0.05, 0.35)
        arr[..., 0] = (bg * 255).astype(np.uint8)
        arr[..., 1] = (bg * 220).astype(np.uint8)
        arr[..., 2] = (bg * 195).astype(np.uint8)
        head = ((u - 0.50) / 0.20) ** 2 + ((v - 0.38) / 0.24) ** 2
        neck = ((u - 0.50) / 0.085) ** 2 + ((v - 0.62) / 0.11) ** 2
        shoulders = ((u - 0.50) / 0.38) ** 2 + ((v - 0.84) / 0.22) ** 2
        mask = (head <= 1.0) | (neck <= 1.0) | (shoulders <= 1.0)
        nx = np.where(head <= 1.0, (u - 0.50) / 0.20, (u - 0.50) / 0.38)
        ny = np.where(head <= 1.0, (v - 0.38) / 0.24, (v - 0.84) / 0.22)
        nz = np.sqrt(np.clip(1.0 - nx * nx - ny * ny, 0.0, 1.0))
        lit = np.clip(-0.55 * nx - 0.45 * ny + 0.72 * nz, 0.06, 1.0)
        nose = np.exp(-(((u - 0.49) / 0.025) ** 2 + ((v - 0.40) / 0.07) ** 2)) * 0.25
        brow = np.exp(-(((u - 0.50) / 0.13) ** 2 + ((v - 0.33) / 0.022) ** 2)) * -0.18
        lit = np.clip(lit + nose + brow, 0.05, 1.0)
        arr[mask, 0] = np.clip((lit[mask] ** 0.85) * 252, 0, 255).astype(np.uint8)
        arr[mask, 1] = np.clip((lit[mask] ** 1.05) * 228, 0, 255).astype(np.uint8)
        arr[mask, 2] = np.clip((lit[mask] ** 1.25) * 195, 0, 255).astype(np.uint8)
        return arr

    # Default: sunset_mountain
    t = np.clip(v / 0.65, 0.0, 1.0)
    arr[..., 0] = np.interp(t, [0.0, 0.35, 0.70, 1.0], [28, 175, 242, 255]).astype(np.uint8)
    arr[..., 1] = np.interp(t, [0.0, 0.35, 0.70, 1.0], [42, 42, 118, 228]).astype(np.uint8)
    arr[..., 2] = np.interp(t, [0.0, 0.35, 0.70, 1.0], [88, 65, 36, 168]).astype(np.uint8)
    sun_d = np.sqrt((u - 0.52) ** 2 + (v - 0.44) ** 2)
    sun_halo = np.exp(-((sun_d / 0.24) ** 2)) * 0.45
    arr[..., 0] = np.clip(arr[..., 0] + sun_halo * 120, 0, 255).astype(np.uint8)
    arr[..., 1] = np.clip(arr[..., 1] + sun_halo * 110, 0, 255).astype(np.uint8)
    arr[..., 2] = np.clip(arr[..., 2] + sun_halo * 90, 0, 255).astype(np.uint8)
    arr[sun_d < 0.13, :3] = [255, 252, 240]
    ridge1 = 0.56 - 0.14 * np.exp(-((u - 0.24) / 0.16) ** 2) - 0.16 * np.exp(-((u - 0.76) / 0.18) ** 2)
    ridge2 = 0.68 - 0.15 * np.exp(-((u - 0.42) / 0.20) ** 2) - 0.12 * np.exp(-((u - 0.86) / 0.15) ** 2)
    ridge3 = 0.80 - 0.11 * np.exp(-((u - 0.16) / 0.18) ** 2) - 0.13 * np.exp(-((u - 0.68) / 0.20) ** 2)
    arr[v >= ridge1, :3] = [120, 36, 56]
    arr[v >= ridge2, :3] = [44, 48, 84]
    arr[v >= ridge3, :3] = [20, 20, 26]
    lake = v >= 0.86
    shimmer = np.exp(-((u - 0.52) / 0.14) ** 2) * (0.5 + 0.5 * np.sin(v * 110.0))
    arr[lake, 0] = np.clip(22 + shimmer[lake] * 220, 0, 255).astype(np.uint8)
    arr[lake, 1] = np.clip(26 + shimmer[lake] * 145, 0, 255).astype(np.uint8)
    arr[lake, 2] = np.clip(38 + shimmer[lake] * 85, 0, 255).astype(np.uint8)
    return arr


# ---------------------------------------------------------------------------
# Core Filament Painting Engine (100% Pure-NumPy — Zero Pillow, Zero 'open')
# ---------------------------------------------------------------------------
class FilamentPaintingEngine:
    """
    100% Offline Beer-Lambert TD Color Blending + Watertight Heightfield 3MF/STL Engine.
    """

    def load_source_image(self, params: Dict[str, Any], target_max_px: int) -> Tuple[np.ndarray, np.ndarray]:
        """
        Loads either browser-decoded raw RGBA upload ({w, h, b64}) or procedural demo art.
        Applies brightness, contrast, gamma, and smoothing purely in NumPy (zero file I/O).
        """
        upload_rgba = params.get("upload_rgba")
        demo_art = str(params.get("demo_art") or "sunset_mountain")
        rgba: Optional[np.ndarray] = None

        if isinstance(upload_rgba, dict) and upload_rgba.get("b64") and upload_rgba.get("w") and upload_rgba.get("h"):
            try:
                uw = int(upload_rgba["w"])
                uh = int(upload_rgba["h"])
                raw = base64.b64decode(upload_rgba["b64"])
                if 8 <= uw <= 600 and 8 <= uh <= 600 and len(raw) == uw * uh * 4:
                    rgba = np.frombuffer(raw, dtype=np.uint8).reshape((uh, uw, 4))
            except Exception:
                rgba = None

        if rgba is None:
            rgba = generate_demo_artwork(demo_art, size=max(160, target_max_px))

        oh, ow = rgba.shape[:2]
        scale = float(target_max_px) / float(max(ow, oh, 1))
        nw = max(24, int(round(ow * scale)))
        nh = max(24, int(round(oh * scale)))
        res = _np_resize_rgba(rgba, nw, nh)

        rgb = res[..., :3]
        alpha = np.clip(res[..., 3] / 255.0, 0.0, 1.0)

        brightness = max(0.3, min(2.0, float(params.get("brightness", 1.0))))
        contrast = max(0.3, min(2.5, float(params.get("contrast", 1.0))))
        if abs(brightness - 1.0) > 1e-3:
            rgb = rgb * brightness
        if abs(contrast - 1.0) > 1e-3:
            rgb = (rgb - 127.5) * contrast + 127.5
        rgb = np.clip(rgb, 0.0, 255.0)

        smooth = max(0.0, min(3.0, float(params.get("smoothness", 0.6))))
        if smooth >= 0.4:
            rgb = _np_box_blur_3x3(rgb, passes=max(1, int(round(smooth))))

        gamma = max(0.3, min(2.5, float(params.get("gamma", 1.0))))
        if abs(gamma - 1.0) > 1e-3:
            rgb = np.clip(((rgb / 255.0) ** (1.0 / gamma)) * 255.0, 0.0, 255.0)

        if bool(params.get("invert", False)):
            rgb = 255.0 - rgb

        return rgb.astype(np.float32), alpha.astype(np.float32)

    def map_image_to_layers(
        self,
        rgb: np.ndarray,
        lut: np.ndarray,
        filaments: List[Dict[str, Any]],
        params: Dict[str, Any],
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Maps (H, W, 3) RGB image into integer layer map (H, W) in [min_layers, max_layers]
        and simulated perceived RGB (H, W, 3) uint8.
        """
        min_l = max(1, int(params.get("min_layers", 4)))
        max_l = max(min_l + 2, int(params.get("max_layers", 24)))
        map_mode = str(params.get("map_mode") or "luminance")

        # Perceptual luminance [0, 1]
        lum = (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]) / 255.0
        lum = np.clip(lum, 0.0, 1.0)

        if map_mode == "color_match":
            # Chroma-aware perceptual matching against reflected Beer-Lambert LUT[min_l..max_l]
            sub_lut = lut[min_l : max_l + 1]  # (K, 3)
            diff = rgb[:, :, None, :] - sub_lut[None, None, :, :]  # (H, W, K, 3)
            rmean = 0.5 * (rgb[:, :, None, 0] + sub_lut[None, None, :, 0])
            dist2 = (
                (2.0 + rmean / 256.0) * (diff[..., 0] ** 2)
                + 4.0 * (diff[..., 1] ** 2)
                + (2.0 + (255.0 - rmean) / 256.0) * (diff[..., 2] ** 2)
            )
            best_idx = np.argmin(dist2, axis=2)
            layer_map = (best_idx + min_l).astype(np.float32)
            # Edge-preserving smoothing: removes 1-layer speckle without blurring sharp outlines
            smooth_map = float(params.get("smoothness", 0.6))
            if smooth_map >= 0.45:
                blurred = _np_box_blur_3x3(layer_map, passes=1)
                layer_map = np.where(np.abs(layer_map - blurred) <= 2.2, blurred, layer_map)
            layer_idx = np.clip(np.rint(layer_map), min_l, max_l).astype(np.int32)

        elif map_mode == "color_pop":
            # Detect warm/saturated accent pixels and bias them into filament 1's band
            mx = np.max(rgb, axis=2)
            mn = np.min(rgb, axis=2)
            sat = np.where(mx > 1.0, (mx - mn) / np.maximum(mx, 1.0), 0.0)
            pop_thresh = float(params.get("pop_threshold", 0.35))
            # Accent target band = filament[1] if available
            swaps = [int(f["swap_layer"]) for f in filaments]
            accent_lo = swaps[1] if len(swaps) > 1 else min_l
            accent_hi = (swaps[2] - 1) if len(swaps) > 2 else max_l
            base_map = min_l + lum * (max_l - min_l)
            is_accent = sat >= pop_thresh
            accent_map = accent_lo + lum * max(1, accent_hi - accent_lo)
            layer_idx = np.clip(np.rint(np.where(is_accent, accent_map, base_map)), min_l, max_l).astype(np.int32)

        elif map_mode == "poster_comic":
            # Quantize to crisp filament plateaus
            swaps = [int(f["swap_layer"]) for f in filaments]
            n_bands = len(swaps)
            band = np.clip((lum * n_bands).astype(np.int32), 0, n_bands - 1)
            band_tops = []
            for i in range(n_bands):
                top_l = (swaps[i + 1] - 1) if i + 1 < n_bands else max_l
                band_tops.append(max(min_l, top_l))
            tops_arr = np.array(band_tops, dtype=np.int32)
            layer_idx = tops_arr[band]

        else:
            # Classic Luminance Blend
            layer_idx = np.clip(np.rint(min_l + lum * (max_l - min_l)), min_l, max_l).astype(np.int32)

        sim_rgb = np.clip(lut[layer_idx], 0.0, 255.0).astype(np.uint8)
        return layer_idx, sim_rgb

    @staticmethod
    def _rgb_to_hsv_np(rgb: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Vectorized RGB [0..255] -> H [0..360), S [0..1], V [0..1]."""
        r = rgb[..., 0] / 255.0
        g = rgb[..., 1] / 255.0
        b = rgb[..., 2] / 255.0
        mx = np.maximum(np.maximum(r, g), b)
        mn = np.minimum(np.minimum(r, g), b)
        df = mx - mn
        h = np.zeros_like(mx)
        nz = df > 1e-5
        mr = nz & (mx == r)
        mg = nz & (mx == g) & (~mr)
        mb = nz & (~mr) & (~mg)
        h[mr] = (60.0 * ((g[mr] - b[mr]) / df[mr]) + 360.0) % 360.0
        h[mg] = (60.0 * ((b[mg] - r[mg]) / df[mg]) + 120.0) % 360.0
        h[mb] = (60.0 * ((r[mb] - g[mb]) / df[mb]) + 240.0) % 360.0
        s = np.where(mx > 1e-5, df / np.maximum(mx, 1e-5), 0.0)
        return h, s, mx

    def auto_match_palette(self, params: Dict[str, Any], n_colors: int = 5) -> List[Dict[str, Any]]:
        """
        Extracts dominant perceptual hues from the artwork using HSV vibrant-core k-means
        and matches them to real filaments in FILAMENT_LIBRARY with hue-priority distance,
        sorted darkest -> brightest with optimal swap layers.
        """
        min_l = max(1, int(params.get("min_layers", 4)))
        max_l = max(min_l + 6, int(params.get("max_layers", 26)))
        n_colors = max(3, min(6, int(n_colors)))

        rgb, alpha = self.load_source_image(params, target_max_px=140)
        valid_mask = alpha > 0.25
        pixels = rgb[valid_mask] if np.any(valid_mask) else rgb.reshape(-1, 3)
        if pixels.shape[0] > 5000:
            step = max(1, pixels.shape[0] // 5000)
            pixels = pixels[::step]
        pixels = pixels.astype(np.float32)

        lum = 0.299 * pixels[:, 0] + 0.587 * pixels[:, 1] + 0.114 * pixels[:, 2]
        h_px, s_px, v_px = self._rgb_to_hsv_np(pixels)

        # Anchor darkest & brightest pixels, then cluster vibrant saturated hues cleanly
        dark_px = pixels[int(np.argmin(lum))].copy()
        bright_px = pixels[int(np.argmax(lum))].copy()
        sat_mask = (s_px >= 0.34) & (v_px >= 0.25)
        sat_pool = pixels[sat_mask]
        use_sat = sat_pool.shape[0] >= max(40, int(0.025 * pixels.shape[0]))
        accent_pool = sat_pool if use_sat else pixels
        _, a_s, _ = self._rgb_to_hsv_np(accent_pool)

        centers = [dark_px]
        if n_colors >= 2:
            centers.append(bright_px)
        while len(centers) < n_colors:
            c_arr = np.stack(centers, axis=0)
            d2 = np.min(np.sum((accent_pool[:, None, :] - c_arr[None, :, :]) ** 2, axis=2), axis=1)
            score = d2 * (1.0 + 3.0 * a_s)
            centers.append(accent_pool[int(np.argmax(score))].copy())
        c_arr = np.stack(centers, axis=0)

        if n_colors > 2 and use_sat:
            acc = c_arr[2:].copy()
            for _ in range(10):
                d2 = np.sum((accent_pool[:, None, :] - acc[None, :, :]) ** 2, axis=2)
                labels = np.argmin(d2, axis=1)
                for k in range(acc.shape[0]):
                    pts = accent_pool[labels == k]
                    if pts.shape[0] > 0:
                        # Use the vibrant core (top 45% saturation) so anti-aliased edges never dull yellow into beige
                        pts_s = a_s[labels == k]
                        thr = float(np.quantile(pts_s, 0.55))
                        core = pts[pts_s >= thr]
                        acc[k] = np.mean(core if core.shape[0] > 0 else pts, axis=0)
            c_arr[2:] = acc
        else:
            for _ in range(8):
                d2 = np.sum((pixels[:, None, :] - c_arr[None, :, :]) ** 2, axis=2)
                labels = np.argmin(d2, axis=1)
                for k in range(n_colors):
                    pts = pixels[labels == k]
                    if pts.shape[0] > 0:
                        c_arr[k] = np.mean(pts, axis=0)

        # Sort clusters darkest -> brightest
        c_lum = 0.299 * c_arr[:, 0] + 0.587 * c_arr[:, 1] + 0.114 * c_arr[:, 2]
        order = np.argsort(c_lum)
        c_arr = c_arr[order]
        c_lum = c_lum[order]

        # Match each cluster to FILAMENT_LIBRARY using hue-priority perceptual distance
        lib_rgbs = np.array([hex_to_rgb(f["hex"]) for f in FILAMENT_LIBRARY], dtype=np.float32)
        lib_h, lib_s, lib_v = self._rgb_to_hsv_np(lib_rgbs)
        c_h, c_s, c_v = self._rgb_to_hsv_np(c_arr)

        used_ids = set()
        matched: List[Dict[str, Any]] = []
        for idx in range(n_colors):
            target = c_arr[idx]
            diff = lib_rgbs - target[None, :]
            rgb_dist = np.sqrt(2.0 * diff[:, 0] ** 2 + 4.0 * diff[:, 1] ** 2 + 3.0 * diff[:, 2] ** 2)
            # Strong hue + saturation penalty for chromatic clusters so Yellow -> Yellow (never Tan/Gray)
            if c_s[idx] >= 0.30:
                dh = np.abs(lib_h - c_h[idx])
                dh = np.minimum(dh, 360.0 - dh)  # [0..180]
                hue_pen = (dh * 4.5) + np.maximum(0.0, c_s[idx] - lib_s) * 260.0
                dist = rgb_dist + hue_pen
            else:
                dist = rgb_dist + lib_s * 180.0

            best_i = -1
            best_d = 1e9
            for li in range(len(FILAMENT_LIBRARY)):
                fid = FILAMENT_LIBRARY[li]["id"]
                if fid in used_ids:
                    continue
                if dist[li] < best_d:
                    best_d = float(dist[li])
                    best_i = li
            if best_i >= 0 and best_d < 220.0:
                f = FILAMENT_LIBRARY[best_i]
                used_ids.add(f["id"])
                matched.append({
                    "name": f["name"].replace("Bambu ", "").replace("Basic ", "").replace("Matte ", ""),
                    "hex": f["hex"],
                    "td": float(f["td"]),
                    "swap_layer": 1,
                })
            else:
                r, g, b = [int(np.clip(round(v), 0, 255)) for v in target]
                est_td = round(0.6 + 3.8 * (c_lum[idx] / 255.0), 1)
                matched.append({
                    "name": f"PLA Color {idx + 1}",
                    "hex": "#{:02X}{:02X}{:02X}".format(r, g, b),
                    "td": est_td,
                    "swap_layer": 1,
                })

        # Anchor base black & top white when image has true black outlines / pure white highlights
        if float(np.quantile(lum, 0.04)) <= 28.0 and matched:
            matched[0] = {"name": "PLA Black", "hex": "#141416", "td": 0.6, "swap_layer": 1}
        if float(np.quantile(lum, 0.96)) >= 235.0 and matched:
            matched[-1] = {"name": "PLA Ivory White", "hex": "#FFFFFF", "td": 2.6, "swap_layer": 1}

        # Sort final matched filaments strictly darkest -> brightest and space swap layers
        matched.sort(key=lambda f: 0.299 * hex_to_rgb(f["hex"])[0] + 0.587 * hex_to_rgb(f["hex"])[1] + 0.114 * hex_to_rgb(f["hex"])[2])
        matched[0]["swap_layer"] = 1
        span = max(n_colors, max_l - min_l)
        step = max(2, int(round(span / float(n_colors))))
        prev = min_l
        for i in range(1, len(matched)):
            if i == len(matched) - 1:
                sw = max(prev + 2, min(max_l - 4, min_l + i * step))
            else:
                sw = max(prev + 2, min(max_l - (len(matched) - i) * 2, min_l + i * step))
            matched[i]["swap_layer"] = sw
            prev = sw
        return matched

    def auto_optimize_swaps(self, params: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Computes optimal swap_layer values from the image's perceptual luminance quantiles
        and sorts non-base filaments from darkest to brightest for natural TD blending.
        """
        min_l = max(1, int(params.get("min_layers", 4)))
        max_l = max(min_l + 4, int(params.get("max_layers", 24)))
        fils = sanitize_filaments(params.get("filaments"), max_l)

        # Sort all filaments by luminance (darkest at base -> brightest at top)
        def fil_lum(f: Dict[str, Any]) -> float:
            r, g, b = hex_to_rgb(f["hex"])
            return 0.299 * r + 0.587 * g + 0.114 * b

        fils_sorted = sorted(fils, key=fil_lum)
        rgb, alpha = self.load_source_image(params, target_max_px=128)
        lum = (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]) / 255.0
        valid = lum[alpha > 0.25] if np.any(alpha > 0.25) else lum.ravel()

        n = len(fils_sorted)
        fils_sorted[0]["swap_layer"] = 1
        # Distribute remaining swap layers using image luminance quantiles mapped to [min_l+1 .. max_l-1]
        span = max(1, max_l - min_l)
        prev = min_l
        for i in range(1, n):
            q = float(np.quantile(valid, i / float(n)))
            # Blend quantile with uniform spacing for stability on low-contrast images
            t = 0.65 * q + 0.35 * (i / float(n))
            sw = int(round(min_l + t * span))
            sw = max(prev + 1, min(max_l - (n - 1 - i), sw))
            fils_sorted[i]["swap_layer"] = sw
            prev = sw
        return fils_sorted

    def build_active_mask(
        self,
        alpha: np.ndarray,
        shape_mode: str,
    ) -> np.ndarray:
        """Returns boolean mask (H, W) of printable cells."""
        h, w = alpha.shape
        if shape_mode == "circle":
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
            cy = (h - 1) * 0.5
            cx = (w - 1) * 0.5
            rad = min(h, w) * 0.495
            return ((xx - cx) ** 2 + (yy - cy) ** 2) <= (rad ** 2)
        if shape_mode == "alpha_cutout":
            m = alpha >= 0.35
            if np.sum(m) < max(16, int(0.02 * h * w)):
                return np.ones((h, w), dtype=bool)
            return m
        return np.ones((h, w), dtype=bool)

    @staticmethod
    def _remove_mask_pinches(mask: np.ndarray) -> np.ndarray:
        """Eliminates 2x2 diagonal checkerboard pinches that create non-manifold vertical edges."""
        m = mask.copy()
        if m.shape[0] < 2 or m.shape[1] < 2:
            return m
        for _ in range(8):
            a = m[:-1, :-1]
            b = m[:-1, 1:]
            c = m[1:, :-1]
            d = m[1:, 1:]
            p1 = a & d & (~b) & (~c)
            p2 = b & c & (~a) & (~d)
            if not (np.any(p1) or np.any(p2)):
                break
            m[:-1, 1:] |= p1
            m[:-1, :-1] |= p2
        return m

    def build_watertight_heightfield_mesh(
        self,
        z_map: np.ndarray,
        mask: np.ndarray,
        width_mm: float,
        height_mm: float,
        magnet_pocket: bool = False,
        magnet_dia: float = 10.2,
        magnet_depth: float = 2.1,
        z_bot_mm: float = 0.0,
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Builds a mathematically guaranteed 2-manifold watertight (0 open edges, 0 non-manifold edges,
        100% outward-oriented normals) mesh for ANY boolean cell mask between z_bot_mm and z_map.
        """
        h, w = z_map.shape
        dx = width_mm / float(w)
        dy = height_mm / float(h)
        mask = self._remove_mask_pinches(mask)

        # Ensure every active cell has positive thickness >= 0.04 mm above z_bot_mm
        z_safe = np.maximum(z_map.astype(np.float32), float(z_bot_mm) + 0.04)

        # Compute smooth corner Z on (H+1, W+1) by averaging adjacent active cells
        z_sum = np.zeros((h + 1, w + 1), dtype=np.float32)
        z_cnt = np.zeros((h + 1, w + 1), dtype=np.float32)
        zm = np.where(mask, z_safe, 0.0).astype(np.float32)
        mk = mask.astype(np.float32)

        z_sum[:-1, :-1] += zm
        z_sum[:-1, 1:] += zm
        z_sum[1:, :-1] += zm
        z_sum[1:, 1:] += zm

        z_cnt[:-1, :-1] += mk
        z_cnt[:-1, 1:] += mk
        z_cnt[1:, :-1] += mk
        z_cnt[1:, 1:] += mk

        corner_z_top = np.where(z_cnt > 0.0, z_sum / np.maximum(z_cnt, 1.0), float(z_bot_mm) + 0.04)
        corner_z_bot = np.full((h + 1, w + 1), float(z_bot_mm), dtype=np.float32)

        # Optional recessed magnet pocket on the underside (only on base z_bot_mm == 0)
        if z_bot_mm <= 0.01 and magnet_pocket and magnet_dia > 2.0 and magnet_depth > 0.2:
            gy, gx = np.mgrid[0 : h + 1, 0 : w + 1].astype(np.float32)
            px = gx * dx - width_mm * 0.5
            py = (h - gy) * dy - height_mm * 0.5
            in_mag = (px * px + py * py) <= ((magnet_dia * 0.5) ** 2)
            safe_depth = np.minimum(magnet_depth, np.maximum(0.0, corner_z_top - 0.45))
            corner_z_bot = np.where(in_mag, safe_depth, 0.0)

        # Coordinates: X in [-W/2, +W/2], Y in [-H/2, +H/2] (row 0 = top = +H/2)
        xs = np.linspace(-width_mm * 0.5, width_mm * 0.5, w + 1, dtype=np.float32)
        ys = np.linspace(height_mm * 0.5, -height_mm * 0.5, h + 1, dtype=np.float32)
        gx, gy = np.meshgrid(xs, ys)

        n_grid = (h + 1) * (w + 1)
        top_verts = np.stack([gx.ravel(), gy.ravel(), corner_z_top.ravel()], axis=1)
        bot_verts = np.stack([gx.ravel(), gy.ravel(), corner_z_bot.ravel()], axis=1)
        all_verts = np.vstack([top_verts, bot_verts])

        stride = w + 1
        rr, cc = np.nonzero(mask)
        if rr.size == 0:
            return np.zeros((0, 3), dtype=np.float32), np.zeros((0, 3), dtype=np.int32)

        # Corner indices for active cells: tl=(r,c), tr=(r,c+1), bl=(r+1,c), br=(r+1,c+1)
        tl = rr * stride + cc
        tr = tl + 1
        bl = tl + stride
        br = bl + 1

        # Top faces (outward normal +Z): CCW = (tl, bl, br) and (tl, br, tr)
        top_f1 = np.stack([tl, bl, br], axis=1)
        top_f2 = np.stack([tl, br, tr], axis=1)

        # Bottom faces (outward normal -Z): (btl, bbr, bbl) and (btl, btr, bbr)
        btl = tl + n_grid
        btr = tr + n_grid
        bbl = bl + n_grid
        bbr = br + n_grid
        bot_f1 = np.stack([btl, bbr, bbl], axis=1)
        bot_f2 = np.stack([btl, btr, bbr], axis=1)

        faces_list = [top_f1, top_f2, bot_f1, bot_f2]

        # Pad mask by 1 cell of False to detect all 4 boundary walls vectorially
        pad = np.pad(mask, 1, mode="constant", constant_values=False)

        # 1. North wall (r-1 inactive): outward normal +Y -> (t0, t1, b1) and (t0, b1, b0)
        north = mask & (~pad[:-2, 1:-1])
        nr, nc = np.nonzero(north)
        if nr.size:
            t0 = nr * stride + nc
            t1 = t0 + 1
            b0 = t0 + n_grid
            b1 = t1 + n_grid
            faces_list.append(np.stack([t0, t1, b1], axis=1))
            faces_list.append(np.stack([t0, b1, b0], axis=1))

        # 2. South wall (r+1 inactive): outward normal -Y -> (t1, t0, b0) and (t1, b0, b1)
        south = mask & (~pad[2:, 1:-1])
        sr, sc = np.nonzero(south)
        if sr.size:
            t0 = (sr + 1) * stride + sc
            t1 = t0 + 1
            b0 = t0 + n_grid
            b1 = t1 + n_grid
            faces_list.append(np.stack([t1, t0, b0], axis=1))
            faces_list.append(np.stack([t1, b0, b1], axis=1))

        # 3. West wall (c-1 inactive): outward normal -X -> (t1, t0, b0) and (t1, b0, b1)
        west = mask & (~pad[1:-1, :-2])
        wr, wc = np.nonzero(west)
        if wr.size:
            t0 = wr * stride + wc
            t1 = t0 + stride
            b0 = t0 + n_grid
            b1 = t1 + n_grid
            faces_list.append(np.stack([t1, t0, b0], axis=1))
            faces_list.append(np.stack([t1, b0, b1], axis=1))

        # 4. East wall (c+1 inactive): outward normal +X -> (t0, t1, b1) and (t0, b1, b0)
        east = mask & (~pad[1:-1, 2:])
        er, ec = np.nonzero(east)
        if er.size:
            t0 = er * stride + (ec + 1)
            t1 = t0 + stride
            b0 = t0 + n_grid
            b1 = t1 + n_grid
            faces_list.append(np.stack([t0, t1, b1], axis=1))
            faces_list.append(np.stack([t0, b1, b0], axis=1))

        all_faces = np.vstack(faces_list).astype(np.int32)

        # Compact unused vertices so file size stays minimal
        used = np.unique(all_faces)
        remap = np.full(all_verts.shape[0], -1, dtype=np.int32)
        remap[used] = np.arange(used.size, dtype=np.int32)
        compact_verts = all_verts[used]
        compact_faces = remap[all_faces]
        return compact_verts, compact_faces

    def build_td_calibration_strip(self, params: Dict[str, Any]) -> Tuple[np.ndarray, np.ndarray, Dict[str, Any]]:
        """
        Generates a fast, watertight 10-step TD Calibration Card (110 x 32 mm):
        Steps from 1 layer up to 10 layers (or 20 layers) on a thin base so the user
        can hold it over black/white or backlight to measure real filament Transmission Distance.
        """
        layer_h = max(0.04, min(0.24, float(params.get("layer_h", 0.08))))
        steps = max(6, min(16, int(params.get("cal_steps", 10))))
        step_layers = max(1, min(4, int(params.get("cal_step_layers", 2))))
        width_mm = float(steps) * 10.0 + 10.0
        height_mm = 32.0

        # Grid resolution: 1 mm per cell (fast, razor-sharp steps, 0 open edges)
        w = int(round(width_mm))
        h = int(round(height_mm))
        z_map = np.full((h, w), layer_h * (steps * step_layers + 2), dtype=np.float32)

        # Carve interior recessed stepped strip (4 mm border on top/bottom, 5 mm left/right)
        for s in range(steps):
            c0 = 5 + s * 10
            c1 = c0 + 10
            step_z = max(layer_h, (s + 1) * step_layers * layer_h)
            z_map[4 : h - 4, c0:c1] = step_z

        mask = np.ones((h, w), dtype=bool)
        verts, faces = self.build_watertight_heightfield_mesh(z_map, mask, width_mm, height_mm)
        meta = {
            "mode": "td_calibration",
            "width_mm": round(width_mm, 1),
            "height_mm": round(height_mm, 1),
            "max_z_mm": round(float(np.max(z_map)), 2),
            "steps": steps,
            "step_mm": round(step_layers * layer_h, 2),
            "swaps": [
                {
                    "index": 1,
                    "name": "Test Filament Roll",
                    "hex": "#FFFFFF",
                    "td": 0.0,
                    "layer": 1,
                    "z_mm": round(layer_h, 2),
                    "note": f"Print 100% infill at {layer_h:.2f} mm layer height. First fully opaque step = your real TD!",
                }
            ],
        }
        return verts, faces, meta

    def generate_painting(self, params: Dict[str, Any], for_export: bool = False) -> Dict[str, Any]:
        t0 = time.perf_counter()
        studio_mode = str(params.get("studio_mode") or "painting")

        if studio_mode == "td_calibration":
            verts, faces, meta = self.build_td_calibration_strip(params)
            oe = count_open_edges_fast(faces)
            out: Dict[str, Any] = {
                "ok": True,
                "studio_mode": "td_calibration",
                "meta": meta,
                "triangles": int(faces.shape[0]),
                "open_edges": int(oe),
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                "preview_3d": build_preview_3d_decimated(verts, faces, None, max_tris=2400),
            }
            if for_export:
                swap_txt = self.format_swap_instructions(meta)
                out["swap_text"] = swap_txt
                out["b64_3mf"] = base64.b64encode(pack_3mf_bytes(verts, faces, "TD_Calibration_Strip", swap_txt)).decode("ascii")
                out["b64_stl"] = base64.b64encode(pack_binary_stl_bytes(verts, faces)).decode("ascii")
                out["filename"] = "td_calibration_strip.3mf"
            return out

        base_layer_h = max(0.08, min(0.32, float(params.get("base_layer_h", 0.16))))
        layer_h = max(0.04, min(0.20, float(params.get("layer_h", 0.08))))
        min_layers = max(1, min(12, int(params.get("min_layers", 4))))
        max_layers = max(min_layers + 2, min(64, int(params.get("max_layers", 24))))
        width_mm = max(40.0, min(300.0, float(params.get("width_mm", 150.0))))
        shape_mode = str(params.get("shape_mode") or "framed")
        border_mm = max(0.0, min(15.0, float(params.get("border_mm", 4.0)))) if shape_mode == "framed" else 0.0

        # Use crisp preview resolution for interactive UI, full requested mesh_res for 3MF/STL export
        mesh_res = max(80, min(380, int(params.get("mesh_res", 240))))
        work_px = mesh_res if for_export else max(220, min(mesh_res, 280))

        fils = sanitize_filaments(params.get("filaments"), max_layers)
        lut, _ = compute_td_palette_lut(fils, base_layer_h, layer_h, max_layers)

        rgb, alpha = self.load_source_image(params, target_max_px=work_px)
        h, w = rgb.shape[:2]
        height_mm = width_mm * (float(h) / float(max(1, w)))

        layer_idx, sim_rgb = self.map_image_to_layers(rgb, lut, fils, params)
        mask = self.build_active_mask(alpha, shape_mode)

        # Convert layer index to Z height in mm
        z_map = base_layer_h + (layer_idx.astype(np.float32) - 1.0) * layer_h
        max_z_mm = base_layer_h + (max_layers - 1) * layer_h

        # Optional raised gallery frame border
        if shape_mode == "framed" and border_mm > 0.5:
            bx = max(2, int(round(border_mm / (width_mm / float(w)))))
            by = max(2, int(round(border_mm / (height_mm / float(h)))))
            frame_z = max_z_mm + layer_h * 2.0
            z_map[:by, :] = frame_z
            z_map[-by:, :] = frame_z
            z_map[:, :bx] = frame_z
            z_map[:, -bx:] = frame_z
            # Color frame in top filament color on simulated preview
            top_col = np.clip(lut[max_layers], 0, 255).astype(np.uint8)
            sim_rgb[:by, :] = top_col
            sim_rgb[-by:, :] = top_col
            sim_rgb[:, :bx] = top_col
            sim_rgb[:, -bx:] = top_col

        # Mask out inactive pixels on preview with dark canvas background
        orig_rgba = np.zeros((h, w, 4), dtype=np.uint8)
        orig_rgba[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
        orig_rgba[..., 3] = np.where(mask, 255, 0).astype(np.uint8)

        sim_rgba = np.zeros((h, w, 4), dtype=np.uint8)
        sim_rgba[..., :3] = sim_rgb
        sim_rgba[..., 3] = np.where(mask, 255, 0).astype(np.uint8)

        # Build watertight 3D mesh
        magnet_pocket = bool(params.get("magnet_pocket", False))
        magnet_dia = float(params.get("magnet_dia", 10.2))
        magnet_depth = float(params.get("magnet_depth", 2.1))
        verts, faces = self.build_watertight_heightfield_mesh(
            z_map, mask, width_mm, height_mm,
            magnet_pocket=magnet_pocket, magnet_dia=magnet_dia, magnet_depth=magnet_depth,
        )
        oe = count_open_edges_fast(faces) if for_export else 0

        # Build exact swap recipe
        swaps = []
        for idx, f in enumerate(fils):
            sw_l = int(f["swap_layer"])
            sw_z = base_layer_h + (sw_l - 1) * layer_h
            swaps.append({
                "index": idx + 1,
                "name": f["name"],
                "hex": f["hex"],
                "td": f["td"],
                "layer": sw_l,
                "z_mm": round(sw_z, 2),
                "note": "Start with this filament" if idx == 0 else f"At layer #{sw_l} ({sw_z:.2f} mm) swap to {f['name']}",
            })

        # Filament volume estimate (cm3 -> grams PLA ~1.24 g/cm3 at 100% infill)
        cell_area_mm2 = (width_mm / float(w)) * (height_mm / float(h))
        vol_mm3 = float(np.sum(z_map[mask]) * cell_area_mm2)
        grams_pla = round((vol_mm3 / 1000.0) * 1.24, 1)

        meta = {
            "mode": "painting",
            "width_mm": round(width_mm, 1),
            "height_mm": round(height_mm, 1),
            "max_z_mm": round(float(np.max(z_map[mask])), 2),
            "base_layer_h": base_layer_h,
            "layer_h": layer_h,
            "total_layers": int(round((float(np.max(z_map[mask])) - base_layer_h) / layer_h)) + 1,
            "grams_pla": grams_pla,
            "swaps": swaps,
        }

        swap_txt = self.format_swap_instructions(meta)

        # Encode compact PNG previews for Split View
        def to_data_url(arr_rgba: np.ndarray) -> str:
            return _encode_rgba_png_data_url(arr_rgba)

        # Decimated 3D preview colored by simulated TD RGB
        preview_3d = build_preview_3d_grid(z_map, sim_rgb, mask, width_mm, height_mm, max_grid=104)

        res: Dict[str, Any] = {
            "ok": True,
            "studio_mode": "painting",
            "meta": meta,
            "swap_text": swap_txt,
            "orig_png": to_data_url(orig_rgba),
            "sim_png": to_data_url(sim_rgba),
            "lut_hex": [
                "#{:02x}{:02x}{:02x}".format(int(c[0]), int(c[1]), int(c[2]))
                for c in lut[1 : max_layers + 1]
            ],
            "triangles": int(faces.shape[0]),
            "open_edges": int(oe),
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "preview_3d": preview_3d,
        }

        if for_export:
            export_mode = str(params.get("export_mode") or "single_mesh")
            if export_mode == "ams_zbands":
                parts: List[Dict[str, Any]] = []
                total_oe = 0
                total_part_tris = 0
                for f_i, fil in enumerate(fils):
                    sw_lo = int(fil["swap_layer"])
                    z_lo = 0.0 if f_i == 0 else (base_layer_h + (sw_lo - 1) * layer_h)
                    if f_i + 1 < len(fils):
                        sw_hi = int(fils[f_i + 1]["swap_layer"])
                        z_hi = base_layer_h + (sw_hi - 1) * layer_h
                    else:
                        z_hi = float(np.max(z_map)) + 0.01

                    band_mask = mask.copy() if f_i == 0 else (mask & (z_map > (z_lo + 0.01)))
                    if not np.any(band_mask):
                        continue
                    z_band_top = np.minimum(z_map, z_hi)
                    pv, pf = self.build_watertight_heightfield_mesh(
                        z_band_top,
                        band_mask,
                        width_mm,
                        height_mm,
                        magnet_pocket=(magnet_pocket and f_i == 0),
                        magnet_dia=magnet_dia,
                        magnet_depth=magnet_depth,
                        z_bot_mm=z_lo,
                    )
                    if pf.size == 0:
                        continue
                    total_oe += count_open_edges_fast(pf)
                    total_part_tris += int(pf.shape[0])
                    safe_name = f"{f_i + 1}_{fil['name']}".replace(" ", "_")
                    parts.append({
                        "extruder": f_i + 1,
                        "name": safe_name,
                        "hex": fil["hex"],
                        "verts": pv,
                        "faces": pf,
                    })
                if parts:
                    res["open_edges"] = int(total_oe)
                    res["triangles"] = int(total_part_tris)
                    res["b64_3mf"] = base64.b64encode(
                        pack_3mf_multipart_bytes(parts, "Filament_Painting", meta, swap_txt)
                    ).decode("ascii")
                else:
                    res["b64_3mf"] = base64.b64encode(
                        pack_3mf_bytes(verts, faces, "Filament_Painting", swap_txt, fils[0]["hex"], swaps=swaps)
                    ).decode("ascii")
            else:
                # Authentic HueForge single monolithic watertight mesh (ZERO prime tower, 100% infill)
                res["b64_3mf"] = base64.b64encode(
                    pack_3mf_bytes(verts, faces, "Filament_Painting", swap_txt, fils[0]["hex"], swaps=swaps)
                ).decode("ascii")
            res["b64_stl"] = base64.b64encode(pack_binary_stl_bytes(verts, faces)).decode("ascii")
            res["filename"] = f"filament_painting_{int(round(width_mm))}mm.3mf"
        return res

    def format_swap_instructions(self, meta: Dict[str, Any]) -> str:
        lines = [
            f"=== {PLUGIN_NAME} v{PLUGIN_VERSION} — Print & Swap Recipe ===",
            f"Dimensions: {meta['width_mm']} x {meta['height_mm']} x {meta['max_z_mm']} mm",
        ]
        if meta.get("mode") == "painting":
            lines.append(
                f"Slicer Settings: 100% Infill | Base Layer: {meta['base_layer_h']:.2f} mm | Layer Height: {meta['layer_h']:.2f} mm"
            )
            lines.append(f"Total Layers: {meta['total_layers']} | Est. PLA: ~{meta['grams_pla']} g")
            lines.append("")
            lines.append("Filament Swap Instructions (AMS or M600 Pause at Layer):")
            for s in meta.get("swaps", []):
                if s["index"] == 1:
                    lines.append(f"  1. Start with: {s['name']} ({s['hex']}, TD {s['td']} mm)")
                else:
                    lines.append(
                        f"  {s['index']}. At Layer #{s['layer']} ({s['z_mm']:.2f} mm) -> Swap to {s['name']} ({s['hex']}, TD {s['td']} mm)"
                    )
        else:
            lines.append(f"Steps: {meta['steps']} x {meta['step_mm']} mm increments (100% Infill)")
            lines.append("Hold printed strip over black text / backlight; the first opaque step is your real TD in mm.")
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Fast Watertight Audit, 3D Preview & 3MF / Binary STL Packers (100% In-Memory)
# ---------------------------------------------------------------------------
def count_open_edges_fast(faces: np.ndarray) -> int:
    """
    Strict directed half-edge 2-manifold audit:
    Returns count of open edges + non-manifold edges + orientation-inverted edges.
    A value of 0 mathematically guarantees 0 open edges AND 0 non-manifold edges in OrcaSlicer.
    """
    if faces.size == 0:
        return 0
    e0 = faces[:, [0, 1]]
    e1 = faces[:, [1, 2]]
    e2 = faces[:, [2, 0]]
    dir_edges = np.vstack([e0, e1, e2]).astype(np.int64)
    # 1. Undirected multiplicity must be exactly 2
    undir = np.sort(dir_edges, axis=1)
    ukeys = undir[:, 0] * 10_000_000 + undir[:, 1]
    _, ucounts = np.unique(ukeys, return_counts=True)
    bad_undir = int(np.sum(ucounts != 2))
    # 2. Every directed half-edge (u -> v) must be unique (count == 1) so normals are consistently outward
    dkeys = dir_edges[:, 0] * 10_000_000 + dir_edges[:, 1]
    _, dcounts = np.unique(dkeys, return_counts=True)
    bad_dir = int(np.sum(dcounts != 1))
    return bad_undir + bad_dir


def build_preview_3d_grid(
    z_map: np.ndarray,
    sim_rgb: np.ndarray,
    mask: np.ndarray,
    width_mm: float,
    height_mm: float,
    max_grid: int = 104,
) -> Dict[str, Any]:
    """Builds a compact high-res height+color grid for 60fps directional-lit 3D relief rendering."""
    h, w = z_map.shape
    step = max(1, int(math.ceil(max(h, w) / float(max_grid))))
    zm = z_map[::step, ::step]
    cm = sim_rgb[::step, ::step]
    mm = mask[::step, ::step]
    gh, gw = zm.shape
    z_vis = 2.4
    z_flat = np.where(mm, np.rint(zm * z_vis * 100.0), -1).astype(np.int32).ravel().tolist()
    # Compact palette-indexed RGB for tiny JSON payload
    rgb_packed = (
        (cm[..., 0].astype(np.int32) << 16)
        | (cm[..., 1].astype(np.int32) << 8)
        | cm[..., 2].astype(np.int32)
    ).ravel()
    uniq_vals, inv_idx = np.unique(rgb_packed, return_inverse=True)
    pal = ["#{:06x}".format(int(v)) for v in uniq_vals.tolist()]
    return {
        "mode": "grid",
        "gh": int(gh),
        "gw": int(gw),
        "z": z_flat,
        "pal": pal,
        "ci": inv_idx.astype(np.int32).tolist(),
        "w": round(width_mm, 1),
        "h": round(height_mm, 1),
        "z_scale": z_vis,
    }


def build_preview_3d_decimated(
    verts: np.ndarray,
    faces: np.ndarray,
    color_hex: Optional[str],
    max_tris: int = 2400,
) -> Dict[str, Any]:
    n = faces.shape[0]
    step = max(1, n // max_tris)
    sub = faces[::step]
    tris = []
    col = color_hex or "#38bdf8"
    cols = []
    for a, b, c in sub:
        va, vb, vc = verts[a], verts[b], verts[c]
        tris.append([
            round(float(va[0]), 2), round(float(va[1]), 2), round(float(va[2]) * 2.5, 2),
            round(float(vb[0]), 2), round(float(vb[1]), 2), round(float(vb[2]) * 2.5, 2),
            round(float(vc[0]), 2), round(float(vc[1]), 2), round(float(vc[2]) * 2.5, 2),
        ])
        cols.append(col)
    w = float(np.max(verts[:, 0]) - np.min(verts[:, 0])) if verts.size else 100.0
    h = float(np.max(verts[:, 1]) - np.min(verts[:, 1])) if verts.size else 40.0
    return {"tris": tris, "cols": cols, "w": round(w, 1), "h": round(h, 1), "z_scale": 2.5}


def pack_binary_stl_bytes(verts: np.ndarray, faces: np.ndarray) -> bytes:
    """Packs watertight triangle mesh into compact binary STL strictly in-memory."""
    n_tris = int(faces.shape[0])
    v0 = verts[faces[:, 0]]
    v1 = verts[faces[:, 1]]
    v2 = verts[faces[:, 2]]
    normals = np.cross(v1 - v0, v2 - v0)
    lens = np.linalg.norm(normals, axis=1, keepdims=True)
    normals = np.where(lens > 1e-9, normals / np.maximum(lens, 1e-9), 0.0).astype(np.float32)

    dtype = np.dtype([
        ("n", "<f4", (3,)),
        ("v0", "<f4", (3,)),
        ("v1", "<f4", (3,)),
        ("v2", "<f4", (3,)),
        ("attr", "<u2"),
    ])
    rec = np.zeros(n_tris, dtype=dtype)
    rec["n"] = normals
    rec["v0"] = v0.astype(np.float32)
    rec["v1"] = v1.astype(np.float32)
    rec["v2"] = v2.astype(np.float32)
    header = f"{PLUGIN_NAME} v{PLUGIN_VERSION} by {PLUGIN_AUTHOR}".encode("ascii", "ignore")[:80].ljust(80, b"\x00")
    return header + struct.pack("<I", n_tris) + rec.tobytes()


def _normalize_hex_color(hx: str, fallback: str = "#FFFFFF") -> str:
    s = str(hx or "").strip().upper()
    if not s.startswith("#"):
        s = "#" + s
    return s[:7] if re.fullmatch(r"#[0-9A-F]{6}", s[:7]) else fallback


def _build_live_project_settings(palette_list: List[str]) -> Optional[str]:
    if not orca or not hasattr(orca, "host") or not hasattr(orca.host, "preset_bundle"):
        return None
    try:
        bundle = orca.host.preset_bundle()
        if bundle is None:
            return None
        clean_pal = [_normalize_hex_color(c) for c in palette_list] or ["#141416"]
        n_col = max(1, len(clean_pal))
        fil_names = list(bundle.current_filament_preset_names() or [])
        orig_fil_n = len(fil_names)
        target_n = max(orig_fil_n, n_col)
        _PER_FIL_PREFIXES = (
            "filament_", "hot_plate_", "cool_plate_", "eng_plate_", "textured_plate_",
            "nozzle_temperature", "fan_", "overhang_fan_", "close_fan_", "full_fan_",
            "slow_down_", "reduce_fan_", "additional_cooling_", "pressure_advance",
            "enable_pressure_advance", "activate_air_filtration", "during_print_exhaust_",
            "complete_print_exhaust_", "chamber_temperature", "default_filament_",
            "compatible_printers", "supertack_plate_",
        )
        _PER_FIL_EXACT = ("temperature_vitrification", "required_nozzle_HRC")

        def _is_per_fil(key: str) -> bool:
            return key.startswith(_PER_FIL_PREFIXES) or key in _PER_FIL_EXACT

        def _pad_str_vec(s: str, cur_n: int, want_n: int) -> str:
            if want_n <= cur_n or cur_n <= 0:
                return s
            for sep in (";", ","):
                parts = s.split(sep)
                if len(parts) == cur_n:
                    return sep.join(parts + [parts[-1]] * (want_n - cur_n))
            return s

        cfg: Dict[str, Any] = {}
        for k in (bundle.full_config_keys() or []):
            try:
                v = bundle.full_config_value(k)
            except Exception:
                continue
            if v is None:
                continue
            if isinstance(v, (list, tuple)):
                lst = [str(x) for x in v]
                if orig_fil_n > 0 and len(lst) == orig_fil_n and _is_per_fil(k):
                    lst = lst + [lst[-1]] * max(0, target_n - len(lst))
                cfg[k] = lst
            elif isinstance(v, bool):
                cfg[k] = "1" if v else "0"
            else:
                sv = str(v)
                if target_n > orig_fil_n > 0 and _is_per_fil(k):
                    sv = _pad_str_vec(sv, orig_fil_n, target_n)
                cfg[k] = sv

        if not cfg:
            return None
        try:
            prn = bundle.current_printer_preset()
            if prn and getattr(prn, "name", ""):
                cfg["printer_settings_id"] = str(prn.name)
        except Exception:
            pass
        try:
            proc = bundle.current_process_preset()
            if proc and getattr(proc, "name", ""):
                cfg["print_settings_id"] = str(proc.name)
        except Exception:
            pass
        if fil_names:
            cfg["filament_settings_id"] = (list(fil_names) + [fil_names[-1]] * max(0, target_n - len(fil_names)))[:target_n]

        existing_cols = cfg.get("filament_colour")
        if isinstance(existing_cols, list) and len(existing_cols) >= target_n:
            final_cols = list(existing_cols[:target_n])
        else:
            final_cols = [clean_pal[i % n_col] for i in range(target_n)]
        for idx, hx in enumerate(clean_pal):
            final_cols[idx] = hx
        cfg["filament_colour"] = final_cols
        if "filament_multi_colour" in cfg:
            cfg["filament_multi_colour"] = ";".join(final_cols)
        return json.dumps(cfg, indent=2, ensure_ascii=False)
    except Exception:
        return None


def pack_3mf_multipart_bytes(
    parts: List[Dict[str, Any]],
    assembly_name: str,
    meta: Dict[str, Any],
    swap_notes: str = "",
) -> bytes:
    """
    Packs stacked watertight per-filament Z-band slabs into a native OrcaSlicer multi-color .3MF:
    - <basematerials> with exact filament hex colors
    - Single assembly <object id="1"> containing one watertight <object> per filament band
    - Metadata/model_settings.config assigning extruder="1..N" to each Z-band automatically
    - Metadata/project_settings.config with filament_colour, layer_height, 100% infill
    """
    mat_lines: List[str] = []
    obj_blocks: List[str] = []
    comp_lines: List[str] = []
    ms_part_blocks: List[str] = []
    fil_colors: List[str] = []

    for idx, part in enumerate(parts):
        obj_id = idx + 2
        ext_num = int(part.get("extruder", idx + 1))
        pname = str(part.get("name", f"Color_{ext_num}")).replace('"', "").replace("<", "").replace(">", "")
        phex = str(part.get("hex", "#FFFFFF")).strip().upper()
        if not phex.startswith("#") or len(phex) != 7:
            phex = "#FFFFFF"
        fil_colors.append(phex)
        mat_lines.append(f'      <base name="{pname}" displaycolor="{phex}FF"/>')

        verts = part["verts"]
        faces = part["faces"]
        v_lines = [f'<vertex x="{x:.3f}" y="{y:.3f}" z="{z:.3f}"/>' for x, y, z in verts]
        t_lines = [f'<triangle v1="{int(a)}" v2="{int(b)}" v3="{int(c)}"/>' for a, b, c in faces]
        obj_blocks.append(
            f'    <object id="{obj_id}" type="model" name="{pname}" pid="1" pindex="{idx}">\n'
            '      <mesh>\n'
            '        <vertices>\n'
            + "\n".join(v_lines)
            + '\n        </vertices>\n'
            '        <triangles>\n'
            + "\n".join(t_lines)
            + '\n        </triangles>\n'
            '      </mesh>\n'
            '    </object>'
        )
        comp_lines.append(f'        <component objectid="{obj_id}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>')
        ms_part_blocks.append(
            f'    <part id="{obj_id}" subtype="normal_part">\n'
            f'      <metadata key="name" value="{pname}"/>\n'
            f'      <metadata key="extruder" value="{ext_num}"/>\n'
            '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
            '    </part>'
        )

    asm_id = len(parts) + 2
    model_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
        f'  <metadata name="Application">{PLUGIN_NAME} v{PLUGIN_VERSION}</metadata>\n'
        f'  <metadata name="Designer">{PLUGIN_AUTHOR}</metadata>\n'
        '  <resources>\n'
        '    <basematerials id="1">\n'
        + "\n".join(mat_lines)
        + '\n    </basematerials>\n'
        + "\n".join(obj_blocks)
        + f'\n    <object id="{asm_id}" type="model" name="{assembly_name}">\n'
        '      <components>\n'
        + "\n".join(comp_lines)
        + '\n      </components>\n'
        '    </object>\n'
        '  </resources>\n'
        '  <build>\n'
        f'    <item objectid="{asm_id}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n'
        '  </build>\n'
        '</model>\n'
    )

    model_settings_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<config>\n'
        f'  <object id="{asm_id}">\n'
        f'    <metadata key="name" value="{assembly_name}"/>\n'
        '    <metadata key="extruder" value="1"/>\n'
        '    <metadata key="sparse_infill_density" value="100%"/>\n'
        + "\n".join(ms_part_blocks)
        + '\n  </object>\n'
        '  <plate>\n'
        '    <metadata key="plater_id" value="1"/>\n'
        '    <metadata key="plater_name" value="Filament Painting"/>\n'
        '    <model_instance>\n'
        f'      <metadata key="object_id" value="{asm_id}"/>\n'
        '      <metadata key="instance_id" value="0"/>\n'
        '    </model_instance>\n'
        '  </plate>\n'
        '</config>\n'
    )

    content_types = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        '  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        '  <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
        '  <Default Extension="config" ContentType="text/xml"/>\n'
        '  <Default Extension="txt" ContentType="text/plain"/>\n'
        '</Types>\n'
    )

    rels = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        '  <Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
        '</Relationships>\n'
    )

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("3D/3dmodel.model", model_xml)
        zf.writestr("Metadata/model_settings.config", model_settings_xml)
        proj_cfg = _build_live_project_settings(fil_colors)
        if proj_cfg:
            zf.writestr("Metadata/project_settings.config", proj_cfg)
        if swap_notes:
            zf.writestr("Metadata/swap_instructions.txt", swap_notes)
    return buf.getvalue()


def pack_3mf_bytes(
    verts: np.ndarray,
    faces: np.ndarray,
    obj_name: str,
    swap_notes: str = "",
    base_hex: str = "#141416",
    swaps: Optional[List[Dict[str, Any]]] = None,
) -> bytes:
    """
    Packs a single monolithic HueForge watertight mesh into a clean OrcaSlicer .3MF:
    - 1 single watertight object (0 non-manifold edges, 0 prime tower, preserves user's printer profile)
    - Metadata/model_settings.config sets 100% sparse_infill_density on the object
    - Metadata/swap_instructions.txt embeds exact layer & mm swap recipe
    """
    v_lines = [f'<vertex x="{x:.3f}" y="{y:.3f}" z="{z:.3f}"/>' for x, y, z in verts]
    t_lines = [f'<triangle v1="{int(a)}" v2="{int(b)}" v3="{int(c)}"/>' for a, b, c in faces]
    bhex = base_hex.strip().upper() if base_hex else "#141416"
    if not bhex.startswith("#") or len(bhex) != 7:
        bhex = "#141416"

    model_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
        f'  <metadata name="Application">{PLUGIN_NAME} v{PLUGIN_VERSION}</metadata>\n'
        f'  <metadata name="Designer">{PLUGIN_AUTHOR}</metadata>\n'
        '  <resources>\n'
        '    <basematerials id="1">\n'
        f'      <base name="{obj_name}" displaycolor="{bhex}FF"/>\n'
        '    </basematerials>\n'
        f'    <object id="2" type="model" name="{obj_name}" pid="1" pindex="0">\n'
        '      <mesh>\n'
        '        <vertices>\n'
        + "\n".join(v_lines)
        + '\n        </vertices>\n'
        '        <triangles>\n'
        + "\n".join(t_lines)
        + '\n        </triangles>\n'
        '      </mesh>\n'
        '    </object>\n'
        '  </resources>\n'
        '  <build>\n'
        '    <item objectid="2" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n'
        '  </build>\n'
        '</model>\n'
    )

    model_settings_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<config>\n'
        '  <object id="2">\n'
        f'    <metadata key="name" value="{obj_name}"/>\n'
        '    <metadata key="extruder" value="1"/>\n'
        '    <metadata key="sparse_infill_density" value="100%"/>\n'
        '  </object>\n'
        '  <plate>\n'
        '    <metadata key="plater_id" value="1"/>\n'
        '    <metadata key="plater_name" value="Filament Painting"/>\n'
        '    <model_instance>\n'
        '      <metadata key="object_id" value="2"/>\n'
        '      <metadata key="instance_id" value="0"/>\n'
        '    </model_instance>\n'
        '  </plate>\n'
        '</config>\n'
    )

    custom_gcode_xml = ""
    if swaps and len(swaps) > 1:
        layer_lines = []
        for s in swaps[1:]:
            z_mm = float(s.get("z_mm", 0.0))
            ext = int(s.get("index", 2))
            shex = str(s.get("hex", "#FFFFFF")).strip().upper()
            sname = str(s.get("name", f"Color {ext}")).replace('"', "")
            layer_lines.append(
                f'    <layer top_z="{z_mm:.2f}" type="2" extruder="{ext}" color="{shex}" extra="{sname}" gcode="tool_change"/>'
            )
        custom_gcode_xml = (
            '<?xml version="1.0" encoding="utf-8"?>\n'
            '<custom_gcodes_per_print_z>\n'
            '  <plate>\n'
            '    <plate_info id="1"/>\n'
            + "\n".join(layer_lines)
            + '\n    <mode value="MultiAsSingle"/>\n'
            '  </plate>\n'
            '</custom_gcodes_per_print_z>\n'
        )

    content_types = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        '  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        '  <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
        '  <Default Extension="config" ContentType="text/xml"/>\n  <Default Extension="xml" ContentType="text/xml"/>\n'
        '  <Default Extension="txt" ContentType="text/plain"/>\n'
        '</Types>\n'
    )

    rels = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        '  <Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
        '</Relationships>\n'
    )

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("3D/3dmodel.model", model_xml)
        zf.writestr("Metadata/model_settings.config", model_settings_xml)
        swap_cols = [str(s.get("hex", bhex)) for s in (swaps or []) if s.get("hex")] or [bhex]
        proj_cfg = _build_live_project_settings(swap_cols)
        if proj_cfg:
            zf.writestr("Metadata/project_settings.config", proj_cfg)
        if custom_gcode_xml:
            zf.writestr("Metadata/custom_gcode_per_print_z.xml", custom_gcode_xml)
        if swap_notes:
            zf.writestr("Metadata/swap_instructions.txt", swap_notes)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Dark-Mode Ultrawide/HiDPI UI (7 Languages, Split Optical + 3D Orbit View)
# ---------------------------------------------------------------------------
def build_ui_html() -> str:
    presets_json = json.dumps(PRESETS)
    lib_json = json.dumps(FILAMENT_LIBRARY)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{PLUGIN_NAME} v{PLUGIN_VERSION}</title>
<style>
:root {{
  --bg: #0f1117;
  --panel: #171a23;
  --panel2: #1e2330;
  --border: #2c3347;
  --accent: #38bdf8;
  --accent2: #f97316;
  --ok: #22c55e;
  --text: #e6eaf2;
  --muted: #8e99b3;
  --btn-bg: #252c3f;
  --btn-hover: #2c354c;
  --danger-fg: #fca5a5;
}}
* {{ box-sizing: border-box; }}
html, body {{
  margin: 0; padding: 0; height: 100%; width: 100%;
  background: var(--bg); color: var(--text);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  font-size: 13px; overflow: hidden;
}}
.app {{
  display: grid;
  grid-template-columns: clamp(320px, 26vw, 430px) 1fr;
  grid-template-rows: 50px 1fr;
  height: 100vh; width: 100vw;
}}
.topbar {{
  grid-column: 1 / -1;
  background: var(--panel);
  border-bottom: 1px solid var(--border);
  display: flex; align-items: center; justify-content: space-between;
  padding: 0 16px; gap: 12px;
}}
.brand {{ display: flex; align-items: center; gap: 10px; font-weight: 700; font-size: 15px; }}
.badge {{
  background: rgba(56, 189, 248, 0.14); color: var(--accent);
  border: 1px solid rgba(56, 189, 248, 0.35);
  border-radius: 999px; padding: 2px 8px; font-size: 11px; font-weight: 600;
}}
.top-actions {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }}
.sidebar {{
  background: var(--panel);
  border-right: 1px solid var(--border);
  overflow-y: auto; padding: 12px;
  display: flex; flex-direction: column; gap: 12px;
}}
.card {{
  background: var(--panel2);
  border: 1px solid var(--border);
  border-radius: 10px; padding: 11px;
  display: flex; flex-direction: column; gap: 8px;
}}
.card-title {{
  font-size: 12px; font-weight: 700; text-transform: uppercase;
  letter-spacing: 0.05em; color: var(--accent);
  display: flex; justify-content: space-between; align-items: center;
}}
.row {{ display: flex; gap: 8px; align-items: center; }}
.grid2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }}
label {{ font-size: 11.5px; color: var(--muted); display: flex; flex-direction: column; gap: 4px; flex: 1; }}
input[type="number"], input[type="text"], select {{
  background: var(--bg); color: var(--text);
  border: 1px solid var(--border); border-radius: 6px;
  padding: 6px 8px; font-size: 12.5px; width: 100%;
}}
input[type="range"] {{ width: 100%; accent-color: var(--accent); }}
button {{
  background: var(--btn-bg); color: var(--text);
  border: 1px solid var(--border); border-radius: 7px;
  padding: 7px 11px; font-size: 12.5px; font-weight: 600;
  cursor: pointer; transition: 0.15s;
}}
button:hover {{ border-color: var(--accent); background: var(--btn-hover); }}
button.primary {{ background: linear-gradient(135deg, #0284c7, #2563eb); border-color: transparent; color: #fff; }}
button.primary:hover {{ filter: brightness(1.1); }}
button.accent {{ background: linear-gradient(135deg, #ea580c, #f59e0b); border-color: transparent; color: #fff; }}
button.small {{ padding: 4px 8px; font-size: 11.5px; }}
button.danger {{ color: var(--danger-fg); border-color: rgba(239, 68, 68, 0.35); }}
.fil-item {{
  background: var(--bg); border: 1px solid var(--border);
  border-radius: 8px; padding: 7px 8px;
  display: grid; grid-template-columns: 28px 1fr 56px 56px 24px;
  gap: 6px; align-items: center;
}}
.fil-item input[type="color"] {{
  width: 26px; height: 26px; border: none; background: transparent; padding: 0; cursor: pointer;
}}
.main {{
  display: grid;
  grid-template-rows: 1fr auto;
  overflow: hidden; background: var(--bg);
}}
.viewports {{
  display: grid; grid-template-columns: 1fr 1fr;
  gap: 12px; padding: 12px; overflow: hidden; min-height: 0;
}}
.vp-box {{
  background: var(--panel); border: 1px solid var(--border);
  border-radius: 12px; display: flex; flex-direction: column; overflow: hidden; min-height: 0;
}}
.vp-head {{
  padding: 8px 12px; border-bottom: 1px solid var(--border);
  display: flex; justify-content: space-between; align-items: center;
  font-size: 12px; font-weight: 600; color: var(--muted);
}}
.vp-body {{
  flex: 1; display: flex; align-items: center; justify-content: center;
  position: relative; overflow: hidden; padding: 10px; background: #0a0c10;
}}
.vp-body img {{
  width: 100%; height: 100%; max-width: 100%; max-height: 100%; object-fit: contain;
  border-radius: 6px; box-shadow: 0 10px 28px rgba(0, 0, 0, 0.55);
}}
.vp-body canvas {{ width: 100%; height: 100%; cursor: grab; }}
.vp-body canvas:active {{ cursor: grabbing; }}
.lut-bar {{
  height: 16px; border-radius: 6px; overflow: hidden;
  display: flex; border: 1px solid var(--border); margin-top: 4px;
}}
.bottom-bar {{
  background: var(--panel); border-top: 1px solid var(--border);
  padding: 10px 14px; display: grid; grid-template-columns: 1fr auto;
  gap: 12px; align-items: center;
}}
.swap-strip {{
  display: flex; gap: 8px; flex-wrap: wrap; align-items: center;
}}
.swap-chip {{
  display: inline-flex; align-items: center; gap: 6px;
  background: var(--panel2); border: 1px solid var(--border);
  color: var(--text);
  border-radius: 999px; padding: 4px 10px; font-size: 11.5px; font-weight: 500;
}}
.dot {{ width: 11px; height: 11px; border-radius: 50%; border: 1px solid rgba(255,255,255,0.4); }}
.stats {{ font-size: 11.5px; color: var(--muted); display: flex; gap: 12px; flex-wrap: wrap; }}
.dropzone {{
  border: 1.5px dashed var(--border); border-radius: 8px;
  padding: 10px; text-align: center; cursor: pointer;
  color: var(--muted); font-size: 12px; background: rgba(56, 189, 248, 0.04);
}}
.dropzone:hover {{ border-color: var(--accent); color: var(--text); }}
.status-msg {{ font-size: 11.5px; color: var(--ok); min-height: 16px; }}
@media (max-width: 980px) {{
  .viewports {{ grid-template-columns: 1fr; grid-template-rows: 1fr 1fr; }}
}}

  @media (prefers-color-scheme: light) {{
    :root {{
      --bg: #f6f8fa; --panel: #ffffff; --panel2: #f0f3f7; --card: #f0f3f7; --border: #d0d7de;
      --text: #1f2328; --muted: #57606a; --accent: #0969da;
      --btn-bg: #eef2f6; --btn-hover: #e2e8f0; --danger-fg: #dc2626;
    }}
    body {{ background: var(--bg); color: var(--text); }}
    input, select {{ background: #ffffff; color: #1f2328; border-color: #d0d7de; }}
    .dropzone {{ background: #f6f8fa; color: #1f2328; border-color: #8c959f; }}
  }}
  details.adv-details {{
    border: 1px solid var(--border, #2d3748);
    border-radius: 8px; padding: 6px 8px;
    background: rgba(128,128,128,0.05);
  }}
  details.adv-details > summary {{
    cursor: pointer; font-weight: 600; font-size: 12px;
    list-style: none; display: flex; align-items: center; justify-content: space-between;
    user-select: none; padding: 2px 0;
  }}
  details.adv-details > summary::-webkit-details-marker {{ display: none; }}
  details.adv-details > summary::after {{ content: "+"; font-size: 14px; opacity: 0.8; }}
  details.adv-details[open] > summary::after {{ content: "-"; }}
  details.adv-details .adv-body {{ margin-top: 8px; display: flex; flex-direction: column; gap: 8px; }}
</style>
</head>
<body>
<div class="app">
  <div class="topbar">
    <div class="brand">
      <span id="t_title">{PLUGIN_NAME}</span>
      <span class="badge">v{PLUGIN_VERSION} · TD Optical Engine</span>
    </div>
    <div class="top-actions">
      <select id="studioMode" style="width:185px;">
        <option value="painting">Mode: Filament Painting</option>
        <option value="td_calibration">Mode: TD Calibration Strip</option>
      </select>
      <select id="langSel" style="width:92px;">
        <option value="en">English</option>
        <option value="pt">Portugues</option>
        <option value="es">Espanol</option>
        <option value="de">Deutsch</option>
        <option value="fr">Francais</option>
        <option value="zh">Zhongwen</option>
        <option value="ja">Nihongo</option>
      </select>
      <button class="small" id="btnCopySwaps">Copy Swap Recipe</button>
      <button class="accent" id="btnExportSTL">Export STL</button>
      <button class="primary" id="btnExport3MF">Export / Load 3MF</button>
    </div>
  </div>

  <div class="sidebar">
    <!-- 1. Artwork & Presets -->
    <div class="card">
      <div class="card-title"><span id="t_art">1. Artwork & 1-Click Presets</span></div>
      <div class="row">
        <select id="presetSel">
          <option value="sunset_mountain">Preset: Sunset Peaks (5-Color Warm)</option>
          <option value="cyber_wolf">Preset: Cyber Neon Wolf (4-Color Cool)</option>
          <option value="great_wave">Preset: Indigo Wave (4-Color Classic)</option>
          <option value="portrait_sepia">Preset: Chiaroscuro Portrait (Sepia)</option>
          <option value="color_pop_red">Preset: Noir Red Pop (Accent)</option>
        </select>
        <button class="small" id="btnApplyPreset">Load</button>
      </div>
      <div class="dropzone" id="dropzone">Click or drop PNG / JPG / WEBP image here</div>
      <input type="file" id="fileInput" accept="image/png,image/jpeg,image/webp" style="display:none;">
      <div class="grid2">
        <label>Map Mode
          <select id="mapMode">
            <option value="luminance">Luminance TD Blend</option>
            <option value="color_match">Smart Color Match</option>
            <option value="color_pop">Color Pop Accent</option>
            <option value="poster_comic">Poster / Comic Relief</option>
          </select>
        </label>
        <label>Shape / Finish
          <select id="shapeMode">
            <option value="framed">Gallery Framed Plate</option>
            <option value="rect">Flat Rectangular</option>
            <option value="circle">Circular Medallion</option>
            <option value="alpha_cutout">PNG Alpha Cutout</option>
          </select>
        </label>
      </div>
    </div>

    <!-- 2. Filament Stack (Beer-Lambert TD) -->
    <div class="card">
      <div class="card-title">
        <span id="t_stack">2. Filament TD Stack (Bottom to Top)</span>
        <div class="row">
          <button class="small primary" id="btnAutoMatch" title="Extract dominant colors from image & match real filaments">Auto-Match</button>
          <button class="small" id="btnAutoOpt" title="Optimize swap layers for current filaments">Layers</button>
          <button class="small" id="btnAddFil">+ Color</button>
        </div>
      </div>
      <div style="display:grid;grid-template-columns:28px 1fr 56px 56px 24px;gap:6px;font-size:10.5px;color:var(--muted);padding:0 4px;">
        <span>Hex</span><span>Filament Name</span><span>TD mm</span><span>Layer</span><span></span>
      </div>
      <div id="filList" style="display:flex;flex-direction:column;gap:6px;"></div>
      <div class="row" style="margin-top:4px;">
        <select id="libSel" style="flex:1;"></select>
        <button class="small" id="btnAddLib">Add Preset</button>
      </div>
      <div class="lut-bar" id="lutBar" title="Simulated Beer-Lambert TD Color Gradient"></div>
    </div>

    <!-- 3. Slicer & Geometry Parameters -->
    <details class="adv-details" id="advFpDetails">
      <summary>Advanced Geometry, Relief &amp; Tone Controls</summary>
      <div class="adv-body">
<div class="card">
      <div class="card-title"><span id="t_geom">3. Slicer & Relief Geometry</span></div>
      <div class="grid2">
        <label>Width (mm)<input type="number" id="widthMm" value="150" min="40" max="300" step="5"></label>
        <label>Mesh Grid (px)<input type="number" id="meshRes" value="160" min="64" max="280" step="16"></label>
        <label>Base Layer (mm)<input type="number" id="baseLayerH" value="0.16" min="0.08" max="0.32" step="0.02"></label>
        <label>Layer Height (mm)
          <select id="layerH">
            <option value="0.04">0.04 mm (Ultra)</option>
            <option value="0.08" selected>0.08 mm (Standard)</option>
            <option value="0.12">0.12 mm (Fast)</option>
            <option value="0.16">0.16 mm (Draft)</option>
          </select>
        </label>
        <label>Min Layers (Base)<input type="number" id="minLayers" value="4" min="1" max="12"></label>
        <label>Max Layers (Top)<input type="number" id="maxLayers" value="26" min="6" max="60"></label>
      </div>
      <div class="grid2">
        <label>Frame Border (mm)<input type="number" id="borderMm" value="4.0" min="0" max="15" step="0.5"></label>
        <label style="flex-direction:row;align-items:center;gap:6px;margin-top:14px;">
          <input type="checkbox" id="magnetPocket"> Back Magnet (10x2mm)
        </label>
      </div>
      <label style="margin-top:6px;">3MF Export Format
        <select id="exportMode">
          <option value="single_mesh">Single-Mesh Relief (Layer Swaps · No Prime Tower)</option>
          <option value="ams_zbands">Multi-Part Z-Bands (AMS Auto-Extruder)</option>
        </select>
      </label>
    </div>

    <!-- 4. Image Tone & Smoothing -->
    <div class="card">
      <div class="card-title"><span id="t_tone">4. Tone & Printability Smoothing</span></div>
      <div class="grid2">
        <label>Brightness <span id="vBright">1.0</span><input type="range" id="brightness" min="0.4" max="1.8" step="0.05" value="1.0"></label>
        <label>Contrast <span id="vCont">1.05</span><input type="range" id="contrast" min="0.4" max="2.2" step="0.05" value="1.05"></label>
        <label>Gamma <span id="vGamma">1.0</span><input type="range" id="gamma" min="0.4" max="2.0" step="0.05" value="1.0"></label>
        <label>Smoothness <span id="vSmooth">0.3</span><input type="range" id="smoothness" min="0.0" max="2.5" step="0.1" value="0.3"></label>
      </div>
      <div class="row">
        <label style="flex-direction:row;align-items:center;gap:6px;"><input type="checkbox" id="invert"> Invert Depth</label>
        <button class="small" id="btnResetTone">Reset Tone</button>
      </div>
    </div>
  
      </div>
    </details>
  </div>

  <div class="main">
    <div class="viewports">
      <div class="vp-box">
        <div class="vp-head">
          <span id="t_vp_sim">Live Beer-Lambert TD Optical Simulation</span>
          <div class="row">
            <button class="small" id="btnToggleOrig">Hold / Toggle Original</button>
          </div>
        </div>
        <div class="vp-body">
          <img id="simImg" alt="TD Simulation Preview">
        </div>
      </div>

      <div class="vp-box">
        <div class="vp-head">
          <span id="t_vp_3d">Interactive 3D Relief Viewport (Drag to Orbit, Scroll to Zoom)</span>
          <button class="small" id="btnResetCam">Reset View</button>
        </div>
        <div class="vp-body">
          <canvas id="orbitCanvas"></canvas>
        </div>
      </div>
    </div>

    <div class="bottom-bar">
      <div>
        <div class="swap-strip" id="swapStrip"></div>
        <div class="status-msg" id="statusMsg">Ready.</div>
      </div>
      <div class="stats" id="statsBox"></div>
    </div>
  </div>
</div>

<script>
const PRESETS = {presets_json};
const FIL_LIB = {lib_json};

const I18N = {{
  en: {{ art: "1. Artwork & 1-Click Presets", stack: "2. Filament TD Stack (Bottom to Top)", geom: "3. Slicer & Relief Geometry", tone: "4. Tone & Printability Smoothing", sim: "Live Beer-Lambert TD Optical Simulation", v3d: "Interactive 3D Relief Viewport (Drag to Orbit, Scroll to Zoom)" }},
  pt: {{ art: "1. Arte & Presets de 1 Clique", stack: "2. Pilha de Filamentos TD (Base ao Topo)", geom: "3. Fatiamento & Geometria do Relevo", tone: "4. Tons & Suavizacao de Impressao", sim: "Simulacao Optica TD Beer-Lambert ao Vivo", v3d: "Viewport 3D Interativo (Arraste para Girar, Scroll para Zoom)" }},
  es: {{ art: "1. Arte y Presets de 1 Clic", stack: "2. Pila de Filamentos TD (Base a Tope)", geom: "3. Laminado y Geometria del Relieve", tone: "4. Tonos y Suavizado de Impresion", sim: "Simulacion Optica TD Beer-Lambert en Vivo", v3d: "Visor 3D Interactivo (Arrastra para Orbitar, Scroll para Zoom)" }},
  de: {{ art: "1. Motiv & 1-Klick-Presets", stack: "2. Filament-TD-Stapel (Unten nach Oben)", geom: "3. Slicer- & Relief-Geometrie", tone: "4. Tonwerte & Druckglaettung", sim: "Live Beer-Lambert TD-Optiksimulation", v3d: "Interaktive 3D-Vorschau (Ziehen zum Drehen, Scrollen zum Zoomen)" }},
  fr: {{ art: "1. Image & Presets 1-Clic", stack: "2. Pile de Filaments TD (Bas vers Haut)", geom: "3. Tranchage & Geometrie du Relief", tone: "4. Tons & Lissage d'Impression", sim: "Simulation Optique TD Beer-Lambert en Direct", v3d: "Vue 3D Interactive (Glisser pour Pivoter, Molette pour Zoomer)" }},
  zh: {{ art: "1. Tuxiang yu Yijian Yushe", stack: "2. Haocai TD Duiedie (Di zhi Ding)", geom: "3. Qiepian yu Fudiao Jihe", tone: "4. Sediao yu Dayin Pinghua", sim: "Shishi Beer-Lambert TD Guangxue Moni", v3d: "Jiaohushi 3D Shitu (Tuodong Xuanzhuan, Gunlun Suofang)" }},
  ja: {{ art: "1. Ato & 1-Kurikku Purisetto", stack: "2. Firamento TD Sutakku (Shita kara Ue)", geom: "3. Suraisa & Ririfu Keijo", tone: "4. Ton & Insatsu Sumujingu", sim: "Raibu Beer-Lambert TD Kogaku Shimyureshon", v3d: "Intarakutibu 3D Byu (Doraggu de Kaiten, Sukuroru de Zumu)" }}
}};

let state = {{
  studio_mode: "painting",
  demo_art: "sunset_mountain",
  upload_rgba: null,
  map_mode: "color_match",
  shape_mode: "framed",
  export_mode: "single_mesh",
  width_mm: 150,
  mesh_res: 240,
  base_layer_h: 0.16,
  layer_h: 0.08,
  min_layers: 4,
  max_layers: 26,
  border_mm: 4.0,
  magnet_pocket: false,
  brightness: 1.0,
  contrast: 1.05,
  gamma: 1.0,
  smoothness: 0.3,
  invert: false,
  filaments: JSON.parse(JSON.stringify(PRESETS.sunset_mountain.filaments))
}};

let lastResult = null;
let showOriginal = false;
let debounceTimer = null;
let cam = {{ yaw: -0.35, pitch: 0.88, zoom: 1.05, dragging: false, lx: 0, ly: 0 }};

function sendHost(payload) {{
  const msg = JSON.stringify(payload);
  if (window.orca && typeof window.orca.post === "function") {{
    window.orca.post(msg);
  }} else if (window.orca && typeof window.orca.postMessage === "function") {{
    window.orca.postMessage(msg);
  }} else if (window.chrome && window.chrome.webview) {{
    window.chrome.webview.postMessage(msg);
  }} else if (window.webkit && window.webkit.messageHandlers && window.webkit.messageHandlers.orca) {{
    window.webkit.messageHandlers.orca.postMessage(msg);
  }} else {{
    console.log("Host message:", payload.action);
  }}
}}

function populateLib() {{
  const sel = document.getElementById("libSel");
  sel.innerHTML = "";
  FIL_LIB.forEach((f, idx) => {{
    const opt = document.createElement("option");
    opt.value = String(idx);
    opt.textContent = `${{f.name}} (TD ${{f.td}} mm)`;
    sel.appendChild(opt);
  }});
}}

function renderFilaments() {{
  const box = document.getElementById("filList");
  box.innerHTML = "";
  state.filaments.forEach((f, idx) => {{
    const row = document.createElement("div");
    row.className = "fil-item";

    const cIn = document.createElement("input");
    cIn.type = "color";
    cIn.value = f.hex;
    cIn.oninput = () => {{ f.hex = cIn.value; schedulePreview(); }};

    const nIn = document.createElement("input");
    nIn.type = "text";
    nIn.value = f.name;
    nIn.onchange = () => {{ f.name = nIn.value; schedulePreview(); }};

    const tdIn = document.createElement("input");
    tdIn.type = "number";
    tdIn.step = "0.1"; tdIn.min = "0.2"; tdIn.max = "20";
    tdIn.value = f.td;
    tdIn.onchange = () => {{ f.td = parseFloat(tdIn.value) || 2.0; schedulePreview(); }};

    const swIn = document.createElement("input");
    swIn.type = "number";
    swIn.min = "1"; swIn.max = String(state.max_layers);
    swIn.value = f.swap_layer;
    swIn.disabled = (idx === 0);
    swIn.onchange = () => {{ f.swap_layer = Math.max(1, parseInt(swIn.value, 10) || 1); schedulePreview(); }};

    const delBtn = document.createElement("button");
    delBtn.className = "small danger";
    delBtn.textContent = "x";
    delBtn.style.padding = "2px 6px";
    delBtn.disabled = state.filaments.length <= 2;
    delBtn.onclick = () => {{
      if (state.filaments.length > 2) {{
        state.filaments.splice(idx, 1);
        state.filaments[0].swap_layer = 1;
        renderFilaments();
        schedulePreview();
      }}
    }};

    row.append(cIn, nIn, tdIn, swIn, delBtn);
    box.appendChild(row);
  }});
}}

function syncStateFromInputs() {{
  state.studio_mode = document.getElementById("studioMode").value;
  state.map_mode = document.getElementById("mapMode").value;
  state.shape_mode = document.getElementById("shapeMode").value;
  state.export_mode = document.getElementById("exportMode").value;
  state.width_mm = parseFloat(document.getElementById("widthMm").value) || 150;
  state.mesh_res = parseInt(document.getElementById("meshRes").value, 10) || 160;
  state.base_layer_h = parseFloat(document.getElementById("baseLayerH").value) || 0.16;
  state.layer_h = parseFloat(document.getElementById("layerH").value) || 0.08;
  state.min_layers = parseInt(document.getElementById("minLayers").value, 10) || 4;
  state.max_layers = parseInt(document.getElementById("maxLayers").value, 10) || 26;
  state.border_mm = parseFloat(document.getElementById("borderMm").value) || 4.0;
  state.magnet_pocket = document.getElementById("magnetPocket").checked;
  state.brightness = parseFloat(document.getElementById("brightness").value) || 1.0;
  state.contrast = parseFloat(document.getElementById("contrast").value) || 1.0;
  state.gamma = parseFloat(document.getElementById("gamma").value) || 1.0;
  state.smoothness = parseFloat(document.getElementById("smoothness").value) || 0.6;
  state.invert = document.getElementById("invert").checked;
  document.getElementById("vBright").textContent = state.brightness.toFixed(2);
  document.getElementById("vCont").textContent = state.contrast.toFixed(2);
  document.getElementById("vGamma").textContent = state.gamma.toFixed(2);
  document.getElementById("vSmooth").textContent = state.smoothness.toFixed(1);
}}

function syncInputsFromState() {{
  document.getElementById("studioMode").value = state.studio_mode;
  document.getElementById("mapMode").value = state.map_mode;
  document.getElementById("shapeMode").value = state.shape_mode;
  document.getElementById("widthMm").value = state.width_mm;
  document.getElementById("meshRes").value = state.mesh_res;
  document.getElementById("baseLayerH").value = state.base_layer_h;
  document.getElementById("layerH").value = String(state.layer_h);
  document.getElementById("minLayers").value = state.min_layers;
  document.getElementById("maxLayers").value = state.max_layers;
  document.getElementById("borderMm").value = state.border_mm;
  document.getElementById("magnetPocket").checked = state.magnet_pocket;
  document.getElementById("brightness").value = state.brightness;
  document.getElementById("contrast").value = state.contrast;
  document.getElementById("gamma").value = state.gamma;
  document.getElementById("smoothness").value = state.smoothness;
  document.getElementById("invert").checked = state.invert;
  renderFilaments();
}}

function schedulePreview() {{
  syncStateFromInputs();
  clearTimeout(debounceTimer);
  debounceTimer = setTimeout(() => {{
    document.getElementById("statusMsg").textContent = "Computing TD optical blend...";
    sendHost({{ action: "preview", params: state }});
  }}, 140);
}}

function triggerDownload(b64, filename, mime) {{
  const bin = atob(b64);
  const arr = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
  const blob = new Blob([arr], {{ type: mime }});
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url; a.download = filename;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1500);
}}

function draw3D() {{
  const canvas = document.getElementById("orbitCanvas");
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const rect = canvas.getBoundingClientRect();
  if (rect.width < 10 || rect.height < 10) return;
  canvas.width = Math.floor(rect.width * dpr);
  canvas.height = Math.floor(rect.height * dpr);
  const ctx = canvas.getContext("2d");
  ctx.scale(dpr, dpr);
  ctx.fillStyle = "#0a0c10";
  ctx.fillRect(0, 0, rect.width, rect.height);

  if (!lastResult || !lastResult.preview_3d) return;
  const p3 = lastResult.preview_3d;
  const scale = (Math.min(rect.width, rect.height) * 0.78 / Math.max(p3.w, p3.h, 60)) * cam.zoom;
  const cx = rect.width * 0.5;
  const cy = rect.height * 0.54;

  const cyaw = Math.cos(cam.yaw), syaw = Math.sin(cam.yaw);
  const cp = Math.cos(cam.pitch), sp = Math.sin(cam.pitch);

  function proj(x, y, z) {{
    const rx = x * cyaw - y * syaw;
    const ry = x * syaw + y * cyaw;
    const py = ry * cp - z * sp;
    const pz = ry * sp + z * cp;
    return [cx + rx * scale, cy - py * scale, pz];
  }}

  // Draw subtle PEI build-plate grid at Z = 0
  ctx.strokeStyle = "rgba(56, 189, 248, 0.14)";
  ctx.lineWidth = 1;
  const half = Math.max(p3.w, p3.h) * 0.65;
  for (let g = -4; g <= 4; g++) {{
    const pos = (g / 4) * half;
    const a1 = proj(pos, -half, 0), a2 = proj(pos, half, 0);
    ctx.beginPath(); ctx.moveTo(a1[0], a1[1]); ctx.lineTo(a2[0], a2[1]); ctx.stroke();
    const b1 = proj(-half, pos, 0), b2 = proj(half, pos, 0);
    ctx.beginPath(); ctx.moveTo(b1[0], b1[1]); ctx.lineTo(b2[0], b2[1]); ctx.stroke();
  }}

  if (p3.mode === "grid" && p3.gh && p3.gw) {{
    const gh = p3.gh, gw = p3.gw, zArr = p3.z, ciArr = p3.ci, pal = p3.pal;
    const dx = p3.w / Math.max(1, gw - 1);
    const dy = p3.h / Math.max(1, gh - 1);
    const xStart = -p3.w * 0.5, yStart = p3.h * 0.5;
    // Precompute projected grid vertices
    const px = new Float32Array(gh * gw);
    const py = new Float32Array(gh * gw);
    for (let r = 0; r < gh; r++) {{
      const y = yStart - r * dy;
      const rowOff = r * gw;
      for (let c = 0; c < gw; c++) {{
        const idx = rowOff + c;
        const zv = zArr[idx] >= 0 ? zArr[idx] * 0.01 : 0;
        const x = xStart + c * dx;
        const rx = x * cyaw - y * syaw;
        const ry = x * syaw + y * cyaw;
        px[idx] = cx + rx * scale;
        py[idx] = cy - (ry * cp - zv * sp) * scale;
      }}
    }}
    // Parse palette hexes to RGB for fast directional relief shading
    const palR = new Int16Array(pal.length), palG = new Int16Array(pal.length), palB = new Int16Array(pal.length);
    for (let i = 0; i < pal.length; i++) {{
      const v = parseInt(pal[i].slice(1), 16);
      palR[i] = (v >> 16) & 255; palG[i] = (v >> 8) & 255; palB[i] = v & 255;
    }}
    // O(N) back-to-front traversal order based on camera yaw
    const rStart = (cyaw >= 0) ? 0 : gh - 2;
    const rEnd = (cyaw >= 0) ? gh - 1 : -1;
    const rStep = (cyaw >= 0) ? 1 : -1;
    const cStart = (syaw >= 0) ? 0 : gw - 2;
    const cEnd = (syaw >= 0) ? gw - 1 : -1;
    const cStep = (syaw >= 0) ? 1 : -1;

    for (let r = rStart; r !== rEnd; r += rStep) {{
      const row0 = r * gw, row1 = (r + 1) * gw;
      for (let c = cStart; c !== cEnd; c += cStep) {{
        const i00 = row0 + c, i10 = row0 + c + 1, i01 = row1 + c, i11 = row1 + c + 1;
        const z00 = zArr[i00], z10 = zArr[i10], z01 = zArr[i01], z11 = zArr[i11];
        if (z00 < 0 || z10 < 0 || z01 < 0 || z11 < 0) continue;
        // Directional relief shading from local height slope so 3D layer terraces pop
        const dzx = (z10 - z00) * 0.01;
        const dzy = (z01 - z00) * 0.01;
        let shade = 0.94 + Math.max(-0.22, Math.min(0.18, (-dzx * 0.14 + dzy * 0.14)));
        const pi = ciArr[i00];
        const cr = Math.min(255, Math.max(0, Math.round(palR[pi] * shade)));
        const cg = Math.min(255, Math.max(0, Math.round(palG[pi] * shade)));
        const cb = Math.min(255, Math.max(0, Math.round(palB[pi] * shade)));
        ctx.fillStyle = "rgb(" + cr + "," + cg + "," + cb + ")";
        ctx.beginPath();
        ctx.moveTo(px[i00], py[i00]);
        ctx.lineTo(px[i10], py[i10]);
        ctx.lineTo(px[i11], py[i11]);
        ctx.lineTo(px[i01], py[i01]);
        ctx.closePath();
        ctx.fill();
      }}
    }}
    return;
  }}

  if (!p3.tris || !p3.tris.length) return;
  const items = [];
  for (let i = 0; i < p3.tris.length; i++) {{
    const t = p3.tris[i];
    const p0 = proj(t[0], t[1], t[2]);
    const p1 = proj(t[3], t[4], t[5]);
    const p2 = proj(t[6], t[7], t[8]);
    const depth = (p0[2] + p1[2] + p2[2]) / 3;
    items.push({{ p0, p1, p2, depth, col: p3.cols[i] }});
  }}
  items.sort((a, b) => a.depth - b.depth);

  for (const it of items) {{
    ctx.beginPath();
    ctx.moveTo(it.p0[0], it.p0[1]);
    ctx.lineTo(it.p1[0], it.p1[1]);
    ctx.lineTo(it.p2[0], it.p2[1]);
    ctx.closePath();
    ctx.fillStyle = it.col;
    ctx.fill();
  }}
}}

function handleHostResponse(raw) {{
  const data = (typeof raw === "string") ? JSON.parse(raw) : raw;
  if (!data || !data.ok) {{
    document.getElementById("statusMsg").textContent = "Error: " + (data && data.error ? data.error : "Unknown");
    return;
  }}
  if ((data.action === "auto_optimize" || data.action === "auto_match_palette") && data.filaments) {{
    state.filaments = data.filaments;
    if (data.map_mode) {{
      state.map_mode = data.map_mode;
      document.getElementById("mapMode").value = data.map_mode;
    }}
    renderFilaments();
    schedulePreview();
    return;
  }}
  lastResult = data;
  if (data.sim_png) {{
    document.getElementById("simImg").src = showOriginal ? data.orig_png : data.sim_png;
  }}
  if (data.lut_hex) {{
    const bar = document.getElementById("lutBar");
    bar.innerHTML = "";
    data.lut_hex.forEach(hx => {{
      const s = document.createElement("div");
      s.style.flex = "1";
      s.style.background = hx;
      bar.appendChild(s);
    }});
  }}
  const strip = document.getElementById("swapStrip");
  strip.innerHTML = "";
  (data.meta.swaps || []).forEach(sw => {{
    const chip = document.createElement("span");
    chip.className = "swap-chip";
    chip.innerHTML = `<span class="dot" style="background:${{sw.hex}}"></span><strong>L${{sw.layer}}</strong> (${{sw.z_mm}}mm) ${{sw.name}}`;
    strip.appendChild(chip);
  }});
  const st = document.getElementById("statsBox");
  st.innerHTML = `<span>${{data.meta.width_mm}} x ${{data.meta.height_mm}} x ${{data.meta.max_z_mm}} mm</span>`
    + (data.meta.grams_pla ? `<span>~${{data.meta.grams_pla}} g PLA</span>` : "")
    + `<span>${{data.triangles.toLocaleString()}} tris</span>`
    + `<span>${{data.elapsed_ms}} ms</span>`;
  document.getElementById("statusMsg").textContent = data.status_note || "Preview updated (0 open edges watertight).";
  draw3D();

  if (data.download_format === "3mf" && data.b64_3mf) {{
    triggerDownload(data.b64_3mf, data.filename || "filament_painting.3mf", "application/vnd.ms-package.3dmanufacturing-3dmodel+xml");
  }} else if (data.download_format === "stl" && data.b64_stl) {{
    triggerDownload(data.b64_stl, (data.filename || "filament_painting.3mf").replace(".3mf", ".stl"), "application/octet-stream");
  }}
}}

if (window.orca && typeof window.orca.onMessage === "function") window.orca.onMessage(handleHostResponse);
window.__orca_on_message = handleHostResponse;
window.onOrcaMessage = handleHostResponse;
window.addEventListener("message", (ev) => {{
  if (ev && ev.data) handleHostResponse(ev.data);
}});

// Wire UI events
populateLib();
syncInputsFromState();

["studioMode", "mapMode", "shapeMode", "widthMm", "meshRes", "baseLayerH", "layerH", "minLayers", "maxLayers", "borderMm", "magnetPocket", "brightness", "contrast", "gamma", "smoothness", "invert"].forEach(id => {{
  document.getElementById(id).addEventListener("input", schedulePreview);
}});

document.getElementById("btnApplyPreset").onclick = () => {{
  const key = document.getElementById("presetSel").value;
  const p = PRESETS[key];
  if (!p) return;
  state.studio_mode = "painting";
  state.demo_art = p.demo_art;
  state.upload_rgba = null;
  state.map_mode = p.map_mode;
  state.shape_mode = p.shape_mode;
  state.width_mm = p.width_mm;
  state.base_layer_h = p.base_layer_h;
  state.layer_h = p.layer_h;
  state.min_layers = p.min_layers;
  state.max_layers = p.max_layers;
  state.filaments = JSON.parse(JSON.stringify(p.filaments));
  syncInputsFromState();
  schedulePreview();
}};

document.getElementById("btnAddFil").onclick = () => {{
  if (state.filaments.length >= 8) return;
  const last = state.filaments[state.filaments.length - 1];
  state.filaments.push({{
    name: "Custom PLA",
    hex: "#f59e0b",
    td: 4.0,
    swap_layer: Math.min(state.max_layers, last.swap_layer + 3)
  }});
  renderFilaments();
  schedulePreview();
}};

document.getElementById("btnAddLib").onclick = () => {{
  if (state.filaments.length >= 8) return;
  const f = FIL_LIB[parseInt(document.getElementById("libSel").value, 10) || 0];
  const last = state.filaments[state.filaments.length - 1];
  state.filaments.push({{
    name: f.name, hex: f.hex, td: f.td,
    swap_layer: Math.min(state.max_layers, last.swap_layer + 3)
  }});
  renderFilaments();
  schedulePreview();
}};

document.getElementById("btnAutoMatch").onclick = () => {{
  syncStateFromInputs();
  document.getElementById("statusMsg").textContent = "Extracting dominant colors & matching real filaments...";
  sendHost({{ action: "auto_match_palette", params: state }});
}};

document.getElementById("btnAutoOpt").onclick = () => {{
  syncStateFromInputs();
  document.getElementById("statusMsg").textContent = "Auto-optimizing filament swap layers...";
  sendHost({{ action: "auto_optimize", params: state }});
}};

document.getElementById("btnToggleOrig").onclick = () => {{
  showOriginal = !showOriginal;
  if (lastResult && lastResult.sim_png) {{
    document.getElementById("simImg").src = showOriginal ? lastResult.orig_png : lastResult.sim_png;
  }}
}};

document.getElementById("btnResetTone").onclick = () => {{
  state.brightness = 1.0; state.contrast = 1.0; state.gamma = 1.0; state.smoothness = 0.6; state.invert = false;
  syncInputsFromState();
  schedulePreview();
}};

document.getElementById("btnCopySwaps").onclick = () => {{
  if (!lastResult || !lastResult.swap_text) return;
  if (navigator.clipboard) navigator.clipboard.writeText(lastResult.swap_text);
  document.getElementById("statusMsg").textContent = "Swap recipe copied to clipboard!";
}};

document.getElementById("btnExport3MF").onclick = () => {{
  syncStateFromInputs();
  document.getElementById("statusMsg").textContent = "Building watertight 3MF mesh...";
  sendHost({{ action: "export_3mf", params: state }});
}};

document.getElementById("btnExportSTL").onclick = () => {{
  syncStateFromInputs();
  document.getElementById("statusMsg").textContent = "Building watertight STL mesh...";
  sendHost({{ action: "export_stl", params: state }});
}};

document.getElementById("langSel").onchange = () => {{
  const l = I18N[document.getElementById("langSel").value] || I18N.en;
  document.getElementById("t_art").textContent = l.art;
  document.getElementById("t_stack").textContent = l.stack;
  document.getElementById("t_geom").textContent = l.geom;
  document.getElementById("t_tone").textContent = l.tone;
  document.getElementById("t_vp_sim").textContent = l.sim;
  document.getElementById("t_vp_3d").textContent = l.v3d;
}};

// File upload dropzone
const dz = document.getElementById("dropzone");
const fi = document.getElementById("fileInput");
dz.onclick = () => fi.click();
dz.ondragover = (e) => {{ e.preventDefault(); dz.style.borderColor = "#38bdf8"; }};
dz.ondragleave = () => {{ dz.style.borderColor = ""; }};
dz.ondrop = (e) => {{
  e.preventDefault(); dz.style.borderColor = "";
  if (e.dataTransfer.files && e.dataTransfer.files[0]) readImageFile(e.dataTransfer.files[0]);
}};
fi.onchange = () => {{ if (fi.files && fi.files[0]) readImageFile(fi.files[0]); }};

function readImageFile(file) {{
  const r = new FileReader();
  r.onload = () => {{
    const img = new Image();
    img.onload = () => {{
      const maxDim = 400;
      const sc = Math.min(1.0, maxDim / Math.max(img.width, img.height, 1));
      const cw = Math.max(24, Math.round(img.width * sc));
      const ch = Math.max(24, Math.round(img.height * sc));
      const c = document.createElement("canvas");
      c.width = cw; c.height = ch;
      const ctx = c.getContext("2d");
      ctx.drawImage(img, 0, 0, cw, ch);
      const px = ctx.getImageData(0, 0, cw, ch).data;
      let bin = "";
      for (let i = 0; i < px.length; i += 8192) {{
        bin += String.fromCharCode.apply(null, px.subarray(i, Math.min(i + 8192, px.length)));
      }}
      state.upload_rgba = {{ w: cw, h: ch, b64: btoa(bin) }};
      dz.textContent = "Loaded: " + file.name + " (" + cw + "x" + ch + ")";
      syncStateFromInputs();
      document.getElementById("statusMsg").textContent = "Auto-matching filament palette to uploaded artwork...";
      sendHost({{ action: "auto_match_palette", params: state }});
    }};
    img.src = String(r.result || "");
  }};
  r.readAsDataURL(file);
}}

// 3D Orbit Canvas Controls
const cv = document.getElementById("orbitCanvas");
cv.onmousedown = (e) => {{ cam.dragging = true; cam.lx = e.clientX; cam.ly = e.clientY; }};
window.addEventListener("mouseup", () => {{ cam.dragging = false; }});
window.addEventListener("mousemove", (e) => {{
  if (!cam.dragging) return;
  cam.yaw += (e.clientX - cam.lx) * 0.01;
  cam.pitch = Math.max(-1.2, Math.min(1.45, cam.pitch + (e.clientY - cam.ly) * 0.01));
  cam.lx = e.clientX; cam.ly = e.clientY;
  draw3D();
}});
cv.onwheel = (e) => {{
  e.preventDefault();
  cam.zoom = Math.max(0.45, Math.min(2.8, cam.zoom * (e.deltaY > 0 ? 0.92 : 1.08)));
  draw3D();
}};
document.getElementById("btnResetCam").onclick = () => {{
  cam.yaw = -0.55; cam.pitch = 0.62; cam.zoom = 1.05; draw3D();
}};
window.addEventListener("resize", draw3D);

// Initial render
setTimeout(schedulePreview, 120);
</script>
</body>
</html>"""


# ---------------------------------------------------------------------------
# OrcaSlicer 2.5 Mandatory Plugin Registration (@orca.plugin + Pages + Script)
# ---------------------------------------------------------------------------
_ENGINE = FilamentPaintingEngine()
_DOCK_HANDLE: Any = None


def get_html() -> str:
    return build_ui_html()


def get_ui() -> str:
    return get_html()


def _dispatch_message(raw: Any, post_fn: Any) -> Dict[str, Any]:
    try:
        data = json.loads(raw) if isinstance(raw, str) else (raw or {})
        action = str(data.get("action") or "preview")
        params = data.get("params") or {}

        if action == "auto_match_palette":
            n_col = max(3, min(6, len(params.get("filaments") or []) or 5))
            fils = _ENGINE.auto_match_palette(params, n_colors=n_col)
            res: Dict[str, Any] = {
                "ok": True,
                "action": "auto_match_palette",
                "filaments": fils,
                "map_mode": "color_match",
            }
        elif action == "auto_optimize":
            fils = _ENGINE.auto_optimize_swaps(params)
            res = {"ok": True, "action": "auto_optimize", "filaments": fils}
        elif action in ("export_3mf", "export_stl"):
            res = _ENGINE.generate_painting(params, for_export=True)
            res["download_format"] = "3mf" if action == "export_3mf" else "stl"
            res["status_note"] = (
                f"Exported watertight {res['download_format'].upper()} "
                f"({res['triangles']:,} tris, {res['open_edges']} open edges)!"
            )
        else:
            res = _ENGINE.generate_painting(params, for_export=False)
    except Exception as exc:
        res = {"ok": False, "error": str(exc)}
    try:
        post_fn(res)
    except Exception:
        pass
    return res


def _open_or_show_dock() -> Any:
    global _DOCK_HANDLE
    if _DOCK_HANDLE is not None:
        try:
            _DOCK_HANDLE.show()
            return _DOCK_HANDLE
        except Exception:
            _DOCK_HANDLE = None
    ui = getattr(orca, "ui", None) if orca else None
    if ui is None or not hasattr(ui, "create_dock_panel"):
        return None

    def _on_msg(raw: Any) -> None:
        post_fn = (
            (lambda m: _DOCK_HANDLE.post(json.dumps(m)))
            if (_DOCK_HANDLE is not None and hasattr(_DOCK_HANDLE, "post"))
            else (lambda _m: None)
        )
        _dispatch_message(raw, post_fn)

    def _on_close() -> None:
        global _DOCK_HANDLE
        _DOCK_HANDLE = None

    _DOCK_HANDLE = ui.create_dock_panel(
        html=get_html(),
        title=f"{PLUGIN_NAME} v{PLUGIN_VERSION}",
        width=1160,
        height=740,
        on_message=_on_msg,
        on_close=_on_close,
        dock="right",
    )
    return _DOCK_HANDLE


def _close_dock() -> None:
    global _DOCK_HANDLE
    if _DOCK_HANDLE is not None:
        try:
            _DOCK_HANDLE.close()
        except Exception:
            pass
        _DOCK_HANDLE = None


_ScriptBase = getattr(getattr(orca, "script", None), "ScriptPluginCapabilityBase", object) if orca else object
_PagesBase = getattr(getattr(orca, "pages", None), "PagesPluginCapabilityBase", object) if orca else object
_PluginBase = getattr(orca, "base", object) if orca else object


class FilamentPaintingPageCapability(_PagesBase):
    def get_name(self) -> str:
        return PLUGIN_NAME

    def has_config_ui(self) -> bool:
        return False

    def get_ui(self) -> str:
        return get_html()

    def get_html(self) -> str:
        return get_html()

    def on_message(self, raw: Any) -> None:
        post_fn = (lambda m: self.post_message(json.dumps(m))) if hasattr(self, "post_message") else (lambda _m: None)
        _dispatch_message(raw, post_fn)


class FilamentPaintingScriptCapability(_ScriptBase):
    def get_name(self) -> str:
        return PLUGIN_NAME

    def on_unload(self) -> None:
        _close_dock()

    def execute(self) -> Any:
        if not orca:
            _run_self_tests()
            return None
        _open_or_show_dock()
        return orca.ExecutionResult.success(f"{PLUGIN_NAME} v{PLUGIN_VERSION} ready.")


if orca and hasattr(orca, "plugin"):
    @orca.plugin
    class OrcaFilamentPaintingPlugin(_PluginBase):
        def register_capabilities(self) -> None:
            orca.register_capability(FilamentPaintingScriptCapability)
            orca.register_capability(FilamentPaintingPageCapability)


# ---------------------------------------------------------------------------
# Offline Self-Test Suite (6 Comprehensive Watertight + Optical + Export Tests)
# ---------------------------------------------------------------------------
def _run_self_tests() -> None:
    eng = FilamentPaintingEngine()

    # Build a synthetic transparent RGBA logo in pure NumPy for Alpha Cutout test
    yy, xx = np.mgrid[0:96, 0:96]
    d2 = (xx - 48) ** 2 + (yy - 48) ** 2
    logo = np.zeros((96, 96, 4), dtype=np.uint8)
    logo[d2 <= 38 ** 2] = [230, 75, 45, 255]
    logo[d2 <= 18 ** 2] = [255, 245, 210, 255]
    upload_rgba = {"w": 96, "h": 96, "b64": base64.b64encode(logo.tobytes()).decode("ascii")}

    tests = [
        ("sunset_framed_colormatch", {**PRESETS["sunset_mountain"], "mesh_res": 96}),
        ("cyber_wolf_luminance", {**PRESETS["cyber_wolf"], "mesh_res": 96}),
        ("portrait_circle_magnet", {**PRESETS["portrait_sepia"], "mesh_res": 96, "magnet_pocket": True}),
        ("color_pop_red", {**PRESETS["color_pop_red"], "mesh_res": 96}),
        ("alpha_cutout_png_upload", {
            **PRESETS["sunset_mountain"],
            "shape_mode": "alpha_cutout",
            "upload_rgba": upload_rgba,
            "mesh_res": 96,
        }),
        ("td_calibration_strip", {"studio_mode": "td_calibration", "layer_h": 0.08, "cal_steps": 10}),
    ]

    for label, cfg in tests:
        res = eng.generate_painting(cfg, for_export=True)
        assert res.get("ok"), f"Failed {label}: {res}"
        assert res["open_edges"] == 0, f"Open edges in {label}: {res['open_edges']}"
        assert res["triangles"] > 200, f"Too few triangles in {label}"
        assert len(res.get("b64_3mf", "")) > 400
        assert len(res.get("b64_stl", "")) > 400
        json.dumps(res["preview_3d"])
        print(
            f"PASS {label:26s} -> {res['filename']:30s} | tris={res['triangles']:6d} | "
            f"open_edges={res['open_edges']} | {res['elapsed_ms']:5.1f} ms"
        )

    # Test Auto-Optimize Swaps
    opt_fils = eng.auto_optimize_swaps(PRESETS["sunset_mountain"])
    assert len(opt_fils) == 5 and opt_fils[0]["swap_layer"] == 1
    assert all(opt_fils[i]["swap_layer"] > opt_fils[i - 1]["swap_layer"] for i in range(1, len(opt_fils)))
    print(f"PASS auto_optimize_swaps        -> swaps={[f['swap_layer'] for f in opt_fils]}")
    print("ALL 7 FILAMENT PAINTING STUDIO v1.1.0 TESTS PASSED (0 OPEN EDGES, JSON-SAFE 3D)!")


if __name__ == "__main__":
    _run_self_tests()
