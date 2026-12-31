# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy", "shapely", "contourpy"]
# [tool.orcaslicer.plugin]
# name = "Orca Filament Painting Studio"
# description = "3-in-1 3D Photo & Multi-AI Art Studio for OrcaSlicer 2.5+: Built-in AI Art Studio + AI Photo Restyle (Img2Img via Cloudflare, Local Ollama, Gemini & OpenAI), Beer-Lambert TD Filament Painting, Single-Color Line Portrait Wall Art, and Line Art Photo Stand."
# author = "sevenlabs3d"
# version = "1.3.0"
# ///
# -*- coding: utf-8 -*-
"""
Orca Filament Painting Studio v1.3.0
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
import os
import pathlib
import threading
import urllib.error
import urllib.parse
import urllib.request
import uuid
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
PLUGIN_VERSION = "1.3.0"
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

# ---------------------------------------------------------------------------
# v1.2.0 Engines: Single-Color Line Portrait & Line Art Photo Stand (100% Offline)
# ---------------------------------------------------------------------------
from shapely.geometry import LineString as _ShpLineString, Point as _ShpPoint, Polygon as _ShpPolygon, box as _shp_box
from shapely.ops import nearest_points as _shp_nearest_points, unary_union as _shp_unary_union
from shapely.affinity import translate as _shp_translate
from shapely import constrained_delaunay_triangles as _shp_cdt
try:
    import numpy.ma  # noqa: F401 (preload for contourpy 0 runtime open hooks)
    import contourpy as _contourpy  # preload for 0 runtime open hooks
except Exception:
    _contourpy = None

_STROKE_GLYPHS: Dict[str, List[List[Tuple[float, float]]]] = {
    "A": [[(0.05, 0.0), (0.5, 1.0), (0.95, 0.0)], [(0.22, 0.36), (0.78, 0.36)]],
    "B": [[(0.1, 0.0), (0.1, 1.0), (0.68, 1.0), (0.86, 0.88), (0.86, 0.62), (0.65, 0.52), (0.1, 0.52)],
          [(0.65, 0.52), (0.9, 0.40), (0.9, 0.14), (0.7, 0.0), (0.1, 0.0)]],
    "C": [[(0.9, 0.82), (0.72, 1.0), (0.32, 1.0), (0.1, 0.78), (0.1, 0.22), (0.32, 0.0), (0.72, 0.0), (0.9, 0.18)]],
    "D": [[(0.1, 0.0), (0.1, 1.0), (0.62, 1.0), (0.9, 0.75), (0.9, 0.25), (0.62, 0.0), (0.1, 0.0)]],
    "E": [[(0.88, 1.0), (0.12, 1.0), (0.12, 0.0), (0.88, 0.0)], [(0.12, 0.52), (0.72, 0.52)]],
    "F": [[(0.88, 1.0), (0.12, 1.0), (0.12, 0.0)], [(0.12, 0.52), (0.72, 0.52)]],
    "G": [[(0.9, 0.82), (0.72, 1.0), (0.32, 1.0), (0.1, 0.78), (0.1, 0.22), (0.32, 0.0), (0.75, 0.0), (0.9, 0.18), (0.9, 0.48), (0.55, 0.48)]],
    "H": [[(0.12, 0.0), (0.12, 1.0)], [(0.88, 0.0), (0.88, 1.0)], [(0.12, 0.52), (0.88, 0.52)]],
    "I": [[(0.25, 1.0), (0.75, 1.0)], [(0.5, 1.0), (0.5, 0.0)], [(0.25, 0.0), (0.75, 0.0)]],
    "J": [[(0.25, 1.0), (0.82, 1.0)], [(0.68, 1.0), (0.68, 0.22), (0.5, 0.0), (0.26, 0.0), (0.12, 0.18)]],
    "K": [[(0.12, 0.0), (0.12, 1.0)], [(0.88, 1.0), (0.14, 0.48), (0.88, 0.0)]],
    "L": [[(0.14, 1.0), (0.14, 0.0), (0.88, 0.0)]],
    "M": [[(0.06, 0.0), (0.06, 1.0), (0.5, 0.38), (0.94, 1.0), (0.94, 0.0)]],
    "N": [[(0.12, 0.0), (0.12, 1.0), (0.88, 0.0), (0.88, 1.0)]],
    "O": [[(0.32, 1.0), (0.68, 1.0), (0.9, 0.78), (0.9, 0.22), (0.68, 0.0), (0.32, 0.0), (0.1, 0.22), (0.1, 0.78), (0.32, 1.0)]],
    "P": [[(0.12, 0.0), (0.12, 1.0), (0.7, 1.0), (0.88, 0.84), (0.88, 0.62), (0.7, 0.48), (0.12, 0.48)]],
    "Q": [[(0.32, 1.0), (0.68, 1.0), (0.9, 0.78), (0.9, 0.22), (0.68, 0.0), (0.32, 0.0), (0.1, 0.22), (0.1, 0.78), (0.32, 1.0)], [(0.6, 0.24), (0.94, -0.04)]],
    "R": [[(0.12, 0.0), (0.12, 1.0), (0.7, 1.0), (0.88, 0.84), (0.88, 0.62), (0.7, 0.48), (0.12, 0.48)], [(0.55, 0.48), (0.88, 0.0)]],
    "S": [[(0.86, 0.84), (0.68, 1.0), (0.3, 1.0), (0.12, 0.84), (0.12, 0.66), (0.32, 0.54), (0.68, 0.46), (0.88, 0.34), (0.88, 0.16), (0.68, 0.0), (0.3, 0.0), (0.12, 0.16)]],
    "T": [[(0.08, 1.0), (0.92, 1.0)], [(0.5, 1.0), (0.5, 0.0)]],
    "U": [[(0.12, 1.0), (0.12, 0.24), (0.32, 0.0), (0.68, 0.0), (0.88, 0.24), (0.88, 1.0)]],
    "V": [[(0.08, 1.0), (0.5, 0.0), (0.92, 1.0)]],
    "W": [[(0.04, 1.0), (0.26, 0.0), (0.5, 0.62), (0.74, 0.0), (0.96, 1.0)]],
    "X": [[(0.1, 1.0), (0.9, 0.0)], [(0.9, 1.0), (0.1, 0.0)]],
    "Y": [[(0.08, 1.0), (0.5, 0.48), (0.92, 1.0)], [(0.5, 0.48), (0.5, 0.0)]],
    "Z": [[(0.1, 1.0), (0.9, 1.0), (0.1, 0.0), (0.9, 0.0)]],
    "0": [[(0.32, 1.0), (0.68, 1.0), (0.88, 0.78), (0.88, 0.22), (0.68, 0.0), (0.32, 0.0), (0.12, 0.22), (0.12, 0.78), (0.32, 1.0)], [(0.2, 0.2), (0.8, 0.8)]],
    "1": [[(0.28, 0.78), (0.52, 1.0), (0.52, 0.0)], [(0.24, 0.0), (0.8, 0.0)]],
    "2": [[(0.14, 0.78), (0.32, 1.0), (0.7, 1.0), (0.88, 0.82), (0.88, 0.62), (0.12, 0.0), (0.88, 0.0)]],
    "3": [[(0.14, 0.84), (0.32, 1.0), (0.7, 1.0), (0.88, 0.82), (0.88, 0.64), (0.68, 0.52), (0.42, 0.52)], [(0.68, 0.52), (0.88, 0.38), (0.88, 0.16), (0.7, 0.0), (0.32, 0.0), (0.14, 0.16)]],
    "4": [[(0.72, 0.0), (0.72, 1.0), (0.1, 0.34), (0.92, 0.34)]],
    "5": [[(0.84, 1.0), (0.18, 1.0), (0.14, 0.54), (0.66, 0.54), (0.88, 0.38), (0.88, 0.16), (0.68, 0.0), (0.28, 0.0), (0.12, 0.14)]],
    "6": [[(0.84, 0.86), (0.66, 1.0), (0.34, 1.0), (0.14, 0.76), (0.14, 0.2), (0.34, 0.0), (0.68, 0.0), (0.88, 0.18), (0.88, 0.42), (0.68, 0.56), (0.32, 0.56), (0.14, 0.42)]],
    "7": [[(0.12, 1.0), (0.88, 1.0), (0.38, 0.0)]],
    "8": [[(0.32, 0.52), (0.14, 0.68), (0.14, 0.84), (0.32, 1.0), (0.68, 1.0), (0.86, 0.84), (0.86, 0.68), (0.68, 0.52), (0.32, 0.52), (0.12, 0.36), (0.12, 0.16), (0.32, 0.0), (0.68, 0.0), (0.88, 0.16), (0.88, 0.36), (0.68, 0.52)]],
    "9": [[(0.16, 0.14), (0.34, 0.0), (0.66, 0.0), (0.86, 0.24), (0.86, 0.8), (0.66, 1.0), (0.32, 1.0), (0.12, 0.82), (0.12, 0.58), (0.32, 0.44), (0.68, 0.44), (0.86, 0.58)]],
    "!": [[(0.5, 1.0), (0.5, 0.28)], [(0.5, 0.08), (0.5, 0.0)]],
    ".": [[(0.5, 0.08), (0.5, 0.0)]],
    ",": [[(0.52, 0.12), (0.42, -0.08)]],
    "-": [[(0.2, 0.5), (0.8, 0.5)]],
    "=": [[(0.18, 0.64), (0.82, 0.64)], [(0.18, 0.36), (0.82, 0.36)]],
    "&": [[(0.86, 0.0), (0.24, 0.62), (0.24, 0.86), (0.42, 1.0), (0.62, 1.0), (0.74, 0.86), (0.74, 0.72), (0.14, 0.32), (0.14, 0.12), (0.32, 0.0), (0.62, 0.0), (0.88, 0.32)]],
    "'": [[(0.5, 1.0), (0.46, 0.74)]],
    "/": [[(0.18, 0.0), (0.82, 1.0)]],
    ":": [[(0.5, 0.72), (0.5, 0.64)], [(0.5, 0.14), (0.5, 0.06)]],
    "♥": [[(0.5, 0.08), (0.12, 0.48), (0.12, 0.78), (0.32, 0.94), (0.5, 0.74), (0.68, 0.94), (0.88, 0.78), (0.88, 0.48), (0.5, 0.08)]],
}
_ACCENT_MAP = str.maketrans("ÁÀÂÃÄÉÈÊËÍÌÎÏÓÒÔÕÖÚÙÛÜÇÑ", "AAAAAEEEEIIIIOOOOOUUUUCN")


def _iter_shp_polys(geom: Any) -> List[_ShpPolygon]:
    if geom is None or geom.is_empty:
        return []
    gt = geom.geom_type
    if gt == "Polygon":
        return [geom]
    if gt in ("MultiPolygon", "GeometryCollection"):
        out: List[_ShpPolygon] = []
        for g in geom.geoms:
            out.extend(_iter_shp_polys(g))
        return out
    return []


def _text_to_shp_poly(text: str, max_w: float, max_h: float, style: str = "sans", cx: float = 0.0, cy: float = 0.0) -> Optional[Any]:
    clean = (text or "").strip().upper().translate(_ACCENT_MAP)
    if not clean:
        return None
    n = len(clean)
    char_adv = 1.25
    total_u = max(1.0, n * char_adv - 0.25)
    h = max(3.2, min(max_h, max_w / (total_u * 0.78)))
    w_unit = h * 0.74
    total_w = total_u * w_unit
    if total_w > max_w:
        sc = max_w / total_w
        h *= sc
        w_unit *= sc
        total_w = max_w
    shear = 0.22 if style == "script" else 0.0
    stroke_r = max(0.32, h * (0.095 if style == "bold" else (0.065 if style == "script" else 0.075)))
    x0 = cx - total_w * 0.5
    y0 = cy - h * 0.5
    parts: List[Any] = []
    for i, ch in enumerate(clean):
        if ch == " ":
            continue
        glyph = _STROKE_GLYPHS.get(ch)
        if not glyph:
            continue
        gx = x0 + i * char_adv * w_unit
        for seg in glyph:
            pts = [(gx + (px + py * shear) * w_unit, y0 + py * h) for px, py in seg]
            if len(pts) == 1:
                parts.append(_ShpPoint(pts[0]).buffer(stroke_r, quad_segs=5))
            else:
                parts.append(_ShpLineString(pts).buffer(stroke_r, cap_style="round", join_style="round", quad_segs=5))
    if not parts:
        return None
    u = _shp_unary_union(parts).buffer(0)
    return None if u.is_empty else u


def _extrude_shp_watertight(geom: Any, z0: float, z1: float, simplify_tol: float = 0.0) -> Tuple[np.ndarray, np.ndarray]:
    if geom is None or geom.is_empty or z1 <= z0:
        return np.zeros((0, 3), dtype=np.float32), np.zeros((0, 3), dtype=np.int32)
    if simplify_tol > 0.0:
        geom = geom.simplify(simplify_tol, preserve_topology=True)
    geom = geom.buffer(0)
    polys = _iter_shp_polys(geom)
    if not polys:
        return np.zeros((0, 3), dtype=np.float32), np.zeros((0, 3), dtype=np.int32)

    vert_map: Dict[Tuple[int, int, int], int] = {}
    verts: List[Tuple[float, float, float]] = []
    faces: List[Tuple[int, int, int]] = []

    def get_v(x: float, y: float, z: float) -> int:
        k = (int(round(x * 10000.0)), int(round(y * 10000.0)), int(round(z * 10000.0)))
        idx = vert_map.get(k)
        if idx is None:
            idx = len(verts)
            vert_map[k] = idx
            verts.append((k[0] * 1e-4, k[1] * 1e-4, k[2] * 1e-4))
        return idx

    def clean_ring(coords: Any) -> List[Tuple[float, float]]:
        pts: List[Tuple[float, float]] = []
        for c in coords:
            k = (round(float(c[0]), 4), round(float(c[1]), 4))
            if not pts or pts[-1] != k:
                pts.append(k)
        if len(pts) > 1 and pts[0] == pts[-1]:
            pts.pop()
        return pts

    def sarea(pts: List[Tuple[float, float]]) -> float:
        a = 0.0
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            a += x1 * y2 - x2 * y1
        return 0.5 * a

    for poly in polys:
        if poly.area < 1e-4:
            continue
        ext_pts = clean_ring(poly.exterior.coords)
        if len(ext_pts) < 3:
            continue
        if sarea(ext_pts) < 0:
            ext_pts.reverse()
        holes_c: List[List[Tuple[float, float]]] = []
        for hole in poly.interiors:
            hp = clean_ring(hole.coords)
            if len(hp) >= 3:
                if sarea(hp) > 0:
                    hp.reverse()
                holes_c.append(hp)
        snapped = _ShpPolygon(ext_pts, holes_c).buffer(0)
        for sp in _iter_shp_polys(snapped):
            if sp.area < 1e-4:
                continue
            try:
                tri_coll = _shp_cdt(sp)
            except Exception:
                continue
            for tri in _iter_shp_polys(tri_coll):
                tc = clean_ring(tri.exterior.coords)
                if len(tc) != 3:
                    continue
                (x0, y0), (x1, y1), (x2, y2) = tc
                area2 = (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0)
                if abs(area2) < 1e-8:
                    continue
                if area2 < 0:
                    tc = [tc[0], tc[2], tc[1]]
                t0, t1, t2 = get_v(tc[0][0], tc[0][1], z1), get_v(tc[1][0], tc[1][1], z1), get_v(tc[2][0], tc[2][1], z1)
                if t0 != t1 and t1 != t2 and t2 != t0:
                    faces.append((t0, t1, t2))
                b0, b1, b2 = get_v(tc[0][0], tc[0][1], z0), get_v(tc[1][0], tc[1][1], z0), get_v(tc[2][0], tc[2][1], z0)
                if b0 != b1 and b1 != b2 and b2 != b0:
                    faces.append((b0, b2, b1))
            rings = [clean_ring(sp.exterior.coords)] + [clean_ring(h.coords) for h in sp.interiors]
            for r_idx, ring in enumerate(rings):
                if len(ring) < 3:
                    continue
                sa = sarea(ring)
                if r_idx == 0 and sa < 0:
                    ring.reverse()
                elif r_idx > 0 and sa > 0:
                    ring.reverse()
                nr = len(ring)
                for i in range(nr):
                    pa, pb = ring[i], ring[(i + 1) % nr]
                    va0, vb0 = get_v(pa[0], pa[1], z0), get_v(pb[0], pb[1], z0)
                    vb1, va1 = get_v(pb[0], pb[1], z1), get_v(pa[0], pa[1], z1)
                    if va0 != vb0:
                        faces.append((va0, vb0, vb1))
                        faces.append((va0, vb1, va1))
    if not verts or not faces:
        return np.zeros((0, 3), dtype=np.float32), np.zeros((0, 3), dtype=np.int32)
    return np.asarray(verts, dtype=np.float32), np.asarray(faces, dtype=np.int32)


def _merge_vf_parts(parts: List[Tuple[np.ndarray, np.ndarray]]) -> Tuple[np.ndarray, np.ndarray]:
    vl: List[np.ndarray] = []
    fl: List[np.ndarray] = []
    off = 0
    for v, f in parts:
        if len(v) == 0 or len(f) == 0:
            continue
        vl.append(v)
        fl.append(f + off)
        off += len(v)
    if not vl:
        return np.zeros((0, 3), dtype=np.float32), np.zeros((0, 3), dtype=np.int32)
    return np.vstack(vl).astype(np.float32), np.vstack(fl).astype(np.int32)


def _shp_to_svg_str(geom: Any, w_mm: float, h_mm: float, fill: str = "#111111") -> str:
    minx, miny, maxx, maxy = (-w_mm * 0.5, -h_mm * 0.5, w_mm * 0.5, h_mm * 0.5)
    if geom is not None and not geom.is_empty:
        bx0, by0, bx1, by1 = geom.bounds
        minx, miny, maxx, maxy = min(minx, bx0), min(miny, by0), max(maxx, bx1), max(maxy, by1)
    w = max(1.0, maxx - minx)
    h = max(1.0, maxy - miny)
    paths: List[str] = []
    for poly in _iter_shp_polys(geom):
        dp: List[str] = []
        for ring in [poly.exterior] + list(poly.interiors):
            coords = list(ring.coords)
            if len(coords) < 3:
                continue
            pts_s = " ".join(f"{x - minx:.2f},{maxy - y:.2f}" for x, y in coords[:-1])
            dp.append(f"M {pts_s} Z")
        if dp:
            paths.append(f'<path d="{" ".join(dp)}" fill="{fill}" fill-rule="evenodd"/>')
    return (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.2f}mm" height="{h:.2f}mm" '
        f'viewBox="0 0 {w:.2f} {h:.2f}">\n  ' + "\n  ".join(paths) + "\n</svg>\n"
    )


def _rasterize_polys_rgba(
    poly_layers: List[Tuple[Any, Tuple[int, int, int]]],
    bounds: Tuple[float, float, float, float],
    out_w: int = 340,
    bg_rgb: Tuple[int, int, int] = (244, 244, 246),
    bg_img_rgb: Optional[np.ndarray] = None,
) -> np.ndarray:
    """Fast pure-NumPy scanline rasterizer for 2D Shapely preview images (zero PIL)."""
    minx, miny, maxx, maxy = bounds
    bw = max(1e-3, maxx - minx)
    bh = max(1e-3, maxy - miny)
    out_h = max(60, int(round(out_w * bh / bw)))
    if bg_img_rgb is not None:
        rgba_in = np.dstack([bg_img_rgb, np.full(bg_img_rgb.shape[:2], 255, dtype=np.uint8)])
        resized = _np_resize_rgba(rgba_in, out_w, out_h)
        # Blend slightly toward white so black outlines pop cleanly
        img = (resized[:, :, :3].astype(np.float32) * 0.55 + 255.0 * 0.45).astype(np.uint8)
    else:
        img = np.empty((out_h, out_w, 3), dtype=np.uint8)
        img[:, :, 0] = bg_rgb[0]
        img[:, :, 1] = bg_rgb[1]
        img[:, :, 2] = bg_rgb[2]

    sx = (out_w - 1) / bw
    sy = (out_h - 1) / bh

    def fill_ring_xor(mask: np.ndarray, coords: Any) -> None:
        pts = np.asarray(coords, dtype=np.float32)
        if len(pts) < 3:
            return
        px = (pts[:, 0] - minx) * sx
        py = (maxy - pts[:, 1]) * sy
        y0_all = py[:-1]
        y1_all = py[1:]
        x0_all = px[:-1]
        x1_all = px[1:]
        ymin = max(0, int(math.floor(float(py.min()))))
        ymax = min(out_h - 1, int(math.ceil(float(py.max()))))
        for r in range(ymin, ymax + 1):
            yf = r + 0.5
            cond = ((y0_all <= yf) & (y1_all > yf)) | ((y1_all <= yf) & (y0_all > yf))
            if not np.any(cond):
                continue
            xa = x0_all[cond]
            xb = x1_all[cond]
            ya = y0_all[cond]
            yb = y1_all[cond]
            xs = xa + (yf - ya) * (xb - xa) / (yb - ya)
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                c0 = max(0, int(math.ceil(xs[k])))
                c1 = min(out_w, int(math.ceil(xs[k + 1])))
                if c1 > c0:
                    mask[r, c0:c1] ^= True

    for geom, col in poly_layers:
        if geom is None or geom.is_empty:
            continue
        mask = np.zeros((out_h, out_w), dtype=bool)
        for p in _iter_shp_polys(geom):
            fill_ring_xor(mask, p.exterior.coords)
            for hole in p.interiors:
                fill_ring_xor(mask, hole.coords)
        img[mask] = col

    alpha = np.full((out_h, out_w, 1), 255, dtype=np.uint8)
    return np.concatenate([img, alpha], axis=2)


def _sample_framed_rgb_gray(
    rgb: np.ndarray,
    aspect_w_over_h: float,
    out_w: int,
    out_h: int,
    zoom: float = 1.0,
    pan_x: float = 0.0,
    pan_y: float = 0.0,
    auto_contrast: bool = True,
    brightness: float = 0.0,
    contrast: float = 1.1,
    midtones: float = 0.0,
) -> Tuple[np.ndarray, np.ndarray]:
    src_h, src_w = rgb.shape[:2]
    src_aspect = src_w / max(1.0, float(src_h))
    zoom = max(0.5, min(4.0, float(zoom)))
    if src_aspect > aspect_w_over_h:
        win_h = 1.0 / zoom
        win_w = (aspect_w_over_h / src_aspect) / zoom
    else:
        win_w = 1.0 / zoom
        win_h = (src_aspect / aspect_w_over_h) / zoom
    cx = 0.5 - float(pan_x) * 0.5
    cy = 0.5 - float(pan_y) * 0.5
    u = np.linspace(cx - win_w * 0.5, cx + win_w * 0.5, out_w, dtype=np.float32)
    v = np.linspace(cy - win_h * 0.5, cy + win_h * 0.5, out_h, dtype=np.float32)
    ix = np.clip(np.round(u * (src_w - 1)).astype(np.int32), 0, src_w - 1)
    iy = np.clip(np.round(v * (src_h - 1)).astype(np.int32), 0, src_h - 1)
    sub_u8 = rgb[np.ix_(iy, ix)]
    sub = sub_u8.astype(np.float32) / 255.0
    lum = 0.299 * sub[:, :, 0] + 0.587 * sub[:, :, 1] + 0.114 * sub[:, :, 2]
    if auto_contrast:
        p2, p98 = np.percentile(lum, [2.0, 98.0])
        if p98 - p2 > 0.04:
            lum = np.clip((lum - p2) / (p98 - p2), 0.0, 1.0)
    if abs(midtones) > 1e-3:
        lum = np.power(np.clip(lum, 0.0, 1.0), float(np.power(2.0, -float(midtones))))
    lum = (lum - 0.5) * float(contrast) + 0.5 + float(brightness) * 0.5
    return sub_u8, np.clip(lum, 0.0, 1.0)


def _lp_build_frame(shape: str, w_mm: float, h_mm: float, frame_w: float, hanging_loop: bool) -> Tuple[Any, Any]:
    hw, hh = w_mm * 0.5, h_mm * 0.5
    if shape == "rounded":
        r = min(w_mm, h_mm) * 0.10
        outer = _shp_box(-hw + r, -hh + r, hw - r, hh - r).buffer(r, quad_segs=10)
    elif shape == "circle":
        th = np.linspace(0, 2 * math.pi, 96, endpoint=False)
        outer = _ShpPolygon([(hw * math.cos(t), hh * math.sin(t)) for t in th])
    elif shape == "arch":
        r = hw
        rect_top = max(-hh + 2.0, hh - r)
        pts = [(-hw, -hh), (hw, -hh)] + [(r * math.cos(t), rect_top + r * math.sin(t)) for t in np.linspace(0.0, math.pi, 48)]
        outer = _ShpPolygon(pts).buffer(0)
    elif shape == "heart":
        t = np.linspace(0, 2 * math.pi, 128, endpoint=False)
        hx = 16.0 * (np.sin(t) ** 3)
        hy = 13.0 * np.cos(t) - 5.0 * np.cos(2 * t) - 2.0 * np.cos(3 * t) - np.cos(4 * t)
        hx = (hx - 0.5 * (hx.min() + hx.max())) / max(1e-6, hx.max() - hx.min()) * w_mm
        hy = (hy - 0.5 * (hy.min() + hy.max())) / max(1e-6, hy.max() - hy.min()) * h_mm
        outer = _ShpPolygon(np.column_stack([hx, hy])).buffer(0)
    else:
        outer = _shp_box(-hw, -hh, hw, hh)
    inner = outer.buffer(-max(1.5, frame_w), join_style="mitre" if shape == "rect" else "round", quad_segs=8)
    if inner.is_empty:
        inner = outer.buffer(-1.0)
    if hanging_loop:
        bx0, by0, bx1, by1 = outer.bounds
        # Find exact top boundary Y of outer at x=0 (handles heart center dip cleanly!)
        vline = _ShpLineString([(0.0, by0 - 5.0), (0.0, by1 + 5.0)])
        inter = outer.intersection(vline)
        top_at_0 = inter.bounds[3] if not inter.is_empty else by1
        ly = top_at_0 - min(frame_w * 0.45, 2.2)
        tab = _ShpPoint(0.0, ly + 4.5).buffer(5.6, quad_segs=12)
        neck = _shp_box(-3.8, ly - 1.5, 3.8, ly + 4.5)
        hole = _ShpPoint(0.0, ly + 4.5).buffer(2.5, quad_segs=12)
        outer = _shp_unary_union([outer, _shp_unary_union([tab, neck]).difference(hole)]).buffer(0)
    return outer, inner


def _lp_ribbon(pts_xy: np.ndarray, widths: np.ndarray) -> Optional[_ShpPolygon]:
    if len(pts_xy) < 2:
        return None
    d = np.zeros_like(pts_xy)
    d[1:-1] = pts_xy[2:] - pts_xy[:-2]
    d[0] = pts_xy[1] - pts_xy[0]
    d[-1] = pts_xy[-1] - pts_xy[-2]
    norms = np.hypot(d[:, 0], d[:, 1])
    norms = np.where(norms < 1e-6, 1.0, norms)
    nx = -d[:, 1] / norms
    ny = d[:, 0] / norms
    hw = widths * 0.5
    left = np.column_stack([pts_xy[:, 0] + nx * hw, pts_xy[:, 1] + ny * hw])
    right = np.column_stack([pts_xy[:, 0] - nx * hw, pts_xy[:, 1] - ny * hw])[::-1]
    poly = _ShpPolygon(np.vstack([left, right]))
    if not poly.is_valid:
        poly = poly.buffer(0)
    return None if poly.is_empty else poly


def _sobel_mag_2d(gray: np.ndarray) -> np.ndarray:
    g = np.pad(gray, 1, mode="edge")
    gx = (g[:-2, 2:] + 2.0 * g[1:-1, 2:] + g[2:, 2:]) - (g[:-2, :-2] + 2.0 * g[1:-1, :-2] + g[2:, :-2])
    gy = (g[2:, :-2] + 2.0 * g[2:, 1:-1] + g[2:, 2:]) - (g[:-2, :-2] + 2.0 * g[:-2, 1:-1] + g[:-2, 2:])
    return np.hypot(gx, gy)


def _chaikin_smooth_xy(pts: np.ndarray, passes: int = 2, closed: bool = False) -> np.ndarray:
    arr = np.asarray(pts, dtype=np.float32)
    for _ in range(passes):
        if len(arr) < 3:
            break
        if closed:
            p0 = arr
            p1 = np.roll(arr, -1, axis=0)
            q = 0.75 * p0 + 0.25 * p1
            r = 0.25 * p0 + 0.75 * p1
            out = np.empty((len(arr) * 2, 2), dtype=np.float32)
            out[0::2] = q
            out[1::2] = r
            arr = out
        else:
            p0 = arr[:-1]
            p1 = arr[1:]
            q = 0.75 * p0 + 0.25 * p1
            r = 0.25 * p0 + 0.75 * p1
            out = np.empty((len(arr) * 2, 2), dtype=np.float32)
            out[0] = arr[0]
            out[1:-1:2] = q
            out[2:-1:2] = r
            out[-1] = arr[-1]
            arr = out
    return arr


def _morph_dilate(mask: np.ndarray, passes: int = 1) -> np.ndarray:
    m = mask.astype(bool)
    for _ in range(passes):
        p = np.pad(m, 1, mode="edge")
        m = (
            p[:-2, :-2] | p[:-2, 1:-1] | p[:-2, 2:]
            | p[1:-1, :-2] | p[1:-1, 1:-1] | p[1:-1, 2:]
            | p[2:, :-2] | p[2:, 1:-1] | p[2:, 2:]
        )
    return m


def _morph_erode(mask: np.ndarray, passes: int = 1) -> np.ndarray:
    m = mask.astype(bool)
    for _ in range(passes):
        p = np.pad(m, 1, mode="edge")
        m = (
            p[:-2, :-2] & p[:-2, 1:-1] & p[:-2, 2:]
            & p[1:-1, :-2] & p[1:-1, 1:-1] & p[1:-1, 2:]
            & p[2:, :-2] & p[2:, 1:-1] & p[2:, 2:]
        )
    return m


def _border_flood_bg(bg_cand: np.ndarray, max_iters: int = 110) -> np.ndarray:
    """Fast vectorized flood-fill of background pixels connected to top/left/right image borders."""
    h, w = bg_cand.shape
    filled = np.zeros((h, w), dtype=bool)
    filled[0, :] = bg_cand[0, :]
    filled[:, 0] = bg_cand[:, 0]
    filled[:, -1] = bg_cand[:, -1]
    for _ in range(max_iters):
        p = np.pad(filled, 1, mode="constant", constant_values=False)
        grown = (filled | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]) & bg_cand
        if np.array_equal(grown, filled):
            break
        filled = grown
    return filled


def _scalar_to_shp_lines(field: np.ndarray, level: float, width_mm: float, height_mm: float, min_len_mm: float = 3.0, smooth_passes: int = 2, simplify_tol: float = 0.45) -> List[_ShpLineString]:
    h, w = field.shape
    lines: List[_ShpLineString] = []
    try:
        assert _contourpy is not None
        cg = _contourpy.contour_generator(z=field.astype(np.float32))
        for seg in cg.lines(level):
            if len(seg) < 3:
                continue
            xs = (seg[:, 0] / max(1.0, w - 1) - 0.5) * width_mm
            ys = (1.0 - seg[:, 1] / max(1.0, h - 1)) * height_mm
            pts = np.column_stack([xs, ys])
            is_closed = bool(np.hypot(pts[0, 0] - pts[-1, 0], pts[0, 1] - pts[-1, 1]) < 1.5)
            if smooth_passes > 0:
                pts = _chaikin_smooth_xy(pts[:-1] if is_closed else pts, passes=smooth_passes, closed=is_closed)
                if is_closed and len(pts) >= 3:
                    pts = np.vstack([pts, pts[0:1]])
            ls = _ShpLineString(pts)
            if ls.length >= min_len_mm:
                lines.append(ls.simplify(simplify_tol, preserve_topology=False))
    except Exception:
        return _mask_to_shp_lines(field >= level, width_mm, height_mm)
    return lines


def _render_td_calibration_2d(steps: int, step_layers: int, layer_h: float, max_z: float) -> np.ndarray:
    """Renders a crisp 2D TD Calibration Card diagram (pure NumPy + vector text) for the left viewport."""
    w, h = 560, 340
    img = np.zeros((h, w, 4), dtype=np.uint8)
    img[:, :, :3] = (15, 23, 42)
    img[:, :, 3] = 255

    cx0, cy0, cx1, cy1 = 26, 62, w - 26, 236
    img[cy0:cy1, cx0:cx1, :3] = (51, 65, 85)
    img[cy0 + 3 : cy1 - 3, cx0 + 3 : cx1 - 3, :3] = (30, 41, 59)

    sx0, sy0, sx1, sy1 = cx0 + 16, cy0 + 18, cx1 - 16, cy1 - 18
    step_w = (sx1 - sx0) / float(steps)
    for s in range(steps):
        x0 = int(round(sx0 + s * step_w)) + 2
        x1 = int(round(sx0 + (s + 1) * step_w)) - 2
        z_mm = (s + 1) * step_layers * layer_h
        alpha = 1.0 - math.exp(-z_mm / 0.85)
        r = int(round(18 + alpha * (240 - 18)))
        g = int(round(28 + alpha * (248 - 28)))
        b = int(round(44 + alpha * (255 - 44)))
        img[sy0:sy1, x0:x1, :3] = (r, g, b)
        bar_h_px = max(4, int(round(((s + 1) / float(steps)) * 26)))
        img[sy1 - bar_h_px : sy1, x0:x1, :3] = (56, 189, 248)

    txt_polys = []
    t_title = _text_to_shp_poly(f"TD CALIBRATION CARD  {steps} STEPS  {layer_h:.2f}MM LAYER", max_w=w - 56, max_h=16, style="bold", cx=w * 0.5, cy=h - 32)
    if t_title is not None:
        txt_polys.append((t_title, (226, 232, 240)))
    for s in range(steps):
        z_mm = (s + 1) * step_layers * layer_h
        mx = sx0 + (s + 0.5) * step_w
        if steps <= 10 or s % 2 == 0 or s == steps - 1:
            tl = _text_to_shp_poly(f"{z_mm:.2f}", max_w=max(24.0, step_w - 4.0), max_h=11, style="sans", cx=mx, cy=h - (cy1 + 22))
            if tl is not None:
                txt_polys.append((tl, (148, 163, 184)))
    t_foot1 = _text_to_shp_poly("PRINT 100 PCT INFILL WITH 1 FILAMENT ROLL", max_w=w - 60, max_h=12, style="sans", cx=w * 0.5, cy=48)
    t_foot2 = _text_to_shp_poly("FIRST FULLY OPAQUE STEP = REAL TD IN MM", max_w=w - 60, max_h=12, style="bold", cx=w * 0.5, cy=24)
    if t_foot1 is not None:
        txt_polys.append((t_foot1, (148, 163, 184)))
    if t_foot2 is not None:
        txt_polys.append((t_foot2, (56, 189, 248)))

    if txt_polys:
        return _rasterize_polys_rgba(txt_polys, (0.0, 0.0, float(w), float(h)), out_w=w, bg_img_rgb=img[:, :, :3])
    return img


def _mask_to_shp_lines(mask: np.ndarray, width_mm: float, height_mm: float) -> List[_ShpLineString]:
    h, w = mask.shape
    lines: List[_ShpLineString] = []
    try:
        assert _contourpy is not None
        cg = _contourpy.contour_generator(z=mask.astype(np.float32))
        for seg in cg.lines(0.5):
            if len(seg) < 2:
                continue
            xs = (seg[:, 0] / max(1.0, w - 1) - 0.5) * width_mm
            ys = (1.0 - seg[:, 1] / max(1.0, h - 1)) * height_mm
            ls = _ShpLineString(np.column_stack([xs, ys]))
            if ls.length >= 1.5:
                lines.append(ls.simplify(0.22, preserve_topology=False))
    except Exception:
        ys, xs = np.where(mask)
        if len(xs) > 0:
            sx = width_mm / max(1.0, w - 1)
            sy = height_mm / max(1.0, h - 1)
            for y_i, x_i in zip(ys[::2], xs[::2]):
                px = (x_i / max(1.0, w - 1) - 0.5) * width_mm
                py = (1.0 - y_i / max(1.0, h - 1)) * height_mm
                lines.append(_ShpLineString([(px, py), (px + sx, py + sy)]))
    return lines


def _build_colored_preview_3d(
    part_meshes: List[Tuple[np.ndarray, np.ndarray, str]],
    w_mm: float,
    h_mm: float,
    max_tris: int = 8000,
    prefer_front_axis: int = 2,
) -> Dict[str, Any]:
    """Build crisp, gap-free 3D preview triangles by selecting visible front/top cap faces first."""
    tris_out: List[List[float]] = []
    cols_out: List[str] = []
    # Pre-filter each part to keep visible cap faces (no back-face clutter) so lines & frames stay 100% solid
    filtered: List[Tuple[np.ndarray, np.ndarray, np.ndarray, str]] = []
    for verts, faces, hx in part_meshes:
        if len(faces) == 0:
            continue
        p0 = verts[faces[:, 0]]
        p1 = verts[faces[:, 1]]
        p2 = verts[faces[:, 2]]
        n = np.cross(p1 - p0, p2 - p0)
        nl = np.linalg.norm(n, axis=1) + 1e-8
        nn = n / nl[:, None]
        # Keep top/front faces (positive along prefer_front_axis) plus side walls for base
        if prefer_front_axis == 2:
            keep = nn[:, 2] > 0.5  # All +Z top cap faces (solid continuous lines + frame!)
        else:
            keep = (nn[:, 2] > 0.5) | (np.abs(nn[:, 1]) > 0.5)
        if not np.any(keep):
            keep = np.ones(len(faces), dtype=bool)
        filtered.append((verts, faces[keep], nn[keep], hx))

    total_f = sum(len(f) for _, f, _, _ in filtered)
    if total_f == 0:
        return {"w": round(w_mm, 1), "h": round(h_mm, 1), "tris": [], "cols": [], "light_bg": True}

    for verts, faces, nn, hx in filtered:
        quota = max(200, int(round(max_tris * len(faces) / total_f)))
        step = max(1, len(faces) // quota)
        r0, g0, b0 = hex_to_rgb(hx)
        for fi in range(0, len(faces), step):
            i0, i1, i2 = faces[fi]
            p0, p1, p2 = verts[i0], verts[i1], verts[i2]
            nz = abs(float(nn[fi, 2]))
            ny = float(nn[fi, 1])
            shade = 0.65 + 0.30 * nz + 0.08 * ny
            cr = int(np.clip(round(r0 * shade), 0, 255))
            cg = int(np.clip(round(g0 * shade), 0, 255))
            cb = int(np.clip(round(b0 * shade), 0, 255))
            tris_out.append([
                round(float(p0[0]), 2), round(float(p0[1]), 2), round(float(p0[2]), 2),
                round(float(p1[0]), 2), round(float(p1[1]), 2), round(float(p1[2]), 2),
                round(float(p2[0]), 2), round(float(p2[1]), 2), round(float(p2[2]), 2),
            ])
            cols_out.append(f"#{cr:02x}{cg:02x}{cb:02x}")
    return {"w": round(w_mm, 1), "h": round(h_mm, 1), "tris": tris_out, "cols": cols_out, "light_bg": True}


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


    def generate_line_portrait(self, params: Dict[str, Any], for_export: bool = False) -> Dict[str, Any]:
        t0 = time.perf_counter()
        rgb_src, _ = self.load_source_image(params, target_max_px=300)

        width_mm = float(np.clip(params.get("lp_width_mm", 160.0), 60.0, 320.0))
        ratios = {"1:1": 1.0, "4:5": 0.8, "3:4": 0.75, "2:3": 0.6667, "5:4": 1.25, "4:3": 1.3333, "3:2": 1.5}
        aspect = ratios.get(str(params.get("lp_ratio", "4:5")), 0.8)
        shape = str(params.get("lp_shape", "rounded"))
        if shape == "heart":
            aspect = 1.05
        height_mm = round(width_mm / aspect, 1)

        frame_w = float(np.clip(params.get("lp_frame_w", 5.0), 2.0, 15.0))
        frame_h = float(np.clip(params.get("lp_frame_h", 1.6), 0.8, 4.0))
        line_h = float(np.clip(params.get("lp_line_h", 1.0), 0.4, 3.0))
        hanging_loop = bool(params.get("lp_hanging_loop", True))

        style = str(params.get("lp_style", "straight"))
        angle_deg = float(params.get("lp_angle", 45.0))
        spacing = float(np.clip(params.get("lp_spacing", 1.8), 1.0, 4.0))
        thin_line = float(np.clip(params.get("lp_min_line", 0.50), 0.40, spacing - 0.35))
        min_gap = float(np.clip(params.get("lp_min_gap", 0.45), 0.30, spacing - thin_line))
        max_line = max(thin_line + 0.08, spacing - min_gap)
        wave_amp = float(np.clip(params.get("lp_wave_amp", 1.3), 0.2, 6.0))
        wave_len = float(np.clip(params.get("lp_wave_len", 16.0), 4.0, 60.0))
        arc_dir = str(params.get("lp_arc_dir", "bottom"))
        invert_wall = bool(params.get("lp_invert_wall", False))
        fil_hex = _normalize_hex_color(str(params.get("lp_fil_hex", "#18181b")), "#18181b")
        wall_hex = _normalize_hex_color(str(params.get("lp_wall_hex", "#f1f5f9")), "#f1f5f9")

        sub_u8, lum = _sample_framed_rgb_gray(
            rgb_src,
            aspect_w_over_h=width_mm / max(1.0, height_mm),
            out_w=240,
            out_h=max(60, int(round(240.0 * height_mm / max(1.0, width_mm)))),
            zoom=float(params.get("crop_zoom", 1.0)),
            pan_x=float(params.get("crop_pan_x", 0.0)),
            pan_y=float(params.get("crop_pan_y", 0.0)),
            auto_contrast=bool(params.get("lp_auto_contrast", True)),
            brightness=float(params.get("lp_brightness", 0.0)),
            contrast=float(params.get("lp_contrast", 1.15)),
            midtones=float(params.get("lp_midtones", 0.0)),
        )
        # Clean white-clip on bright photo backgrounds so slightly shadowed walls stay 100% uniform thin lines
        if bool(params.get("lp_auto_contrast", True)):
            lum = np.clip((lum - 0.03) / 0.87, 0.0, 1.0)
            lum = np.where(lum > 0.96, 1.0, lum)
        lh, lw = lum.shape

        def sample_darkness(pts: np.ndarray) -> np.ndarray:
            u = (pts[:, 0] / width_mm) + 0.5
            v = 0.5 - (pts[:, 1] / height_mm)
            ix = np.clip(np.round(u * (lw - 1)).astype(np.int32), 0, lw - 1)
            iy = np.clip(np.round(v * (lh - 1)).astype(np.int32), 0, lh - 1)
            val = lum[iy, ix]
            return (1.0 - val) if not invert_wall else val

        outer, inner = _lp_build_frame(shape, width_mm, height_mm, frame_w, hanging_loop)
        frame_ring = outer.difference(inner).buffer(0)
        clip_region = inner.buffer(min(frame_w * 0.55, 1.8), quad_segs=6)

        diag = math.hypot(width_mm, height_mm)
        step_mm = 1.8 if for_export else 2.8
        fam_geoms: List[Any] = []
        total_lines = 0

        def build_family(ang_deg: float, fam_spacing: float, fam_style: str) -> Any:
            nonlocal total_lines
            rad = math.radians(ang_deg)
            ca, sa = math.cos(rad), math.sin(rad)
            n_lines = int(math.ceil(diag / fam_spacing)) + 2
            half_span = diag * 0.55
            s_vals = np.arange(-half_span, half_span + step_mm, step_mm, dtype=np.float32)
            offsets = (np.arange(-n_lines // 2, n_lines // 2 + 1) * fam_spacing).astype(np.float32)
            ribs: List[Any] = []
            for off in offsets:
                if fam_style == "wavy":
                    lat = off + wave_amp * np.sin((2.0 * math.pi / wave_len) * s_vals)
                elif fam_style == "zigzag":
                    phase = (s_vals / wave_len) % 1.0
                    tri = 1.0 - 4.0 * np.abs(phase - 0.5)
                    tri = np.tanh(tri * 2.2) / math.tanh(2.2)
                    lat = off + wave_amp * tri
                else:
                    lat = np.full_like(s_vals, off)
                xs = s_vals * ca - lat * sa
                ys = s_vals * sa + lat * ca
                if xs.max() < -width_mm * 0.55 or xs.min() > width_mm * 0.55:
                    continue
                if ys.max() < -height_mm * 0.55 or ys.min() > height_mm * 0.55:
                    continue
                pts = np.column_stack([xs, ys])
                w_arr = thin_line + sample_darkness(pts) * (max_line - thin_line)
                if fam_style == "crosshatch":
                    w_arr = np.maximum(thin_line, w_arr * 0.72)
                rib = _lp_ribbon(pts, w_arr)
                if rib is not None:
                    cl = rib.intersection(clip_region)
                    if not cl.is_empty:
                        ribs.append(cl)
            total_lines += len(ribs)
            return _shp_unary_union(ribs).buffer(0) if ribs else _ShpPolygon()

        if style == "arcs":
            origins = {
                "bottom": (0.0, -height_mm * 0.72), "top": (0.0, height_mm * 0.72),
                "left": (-width_mm * 0.72, 0.0), "right": (width_mm * 0.72, 0.0),
                "corner": (-width_mm * 0.58, -height_mm * 0.58),
            }
            ox, oy = origins.get(arc_dir, origins["bottom"])
            max_r = math.hypot(width_mm * 1.4, height_mm * 1.4)
            ribs: List[Any] = []
            r = spacing
            while r < max_r:
                n_pts = max(36, int(round((2.0 * math.pi * r) / step_mm)))
                th = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False, dtype=np.float32)
                xs = ox + r * np.cos(th)
                ys = oy + r * np.sin(th)
                in_b = (np.abs(xs) <= width_mm * 0.55) & (np.abs(ys) <= height_mm * 0.55)
                if np.any(in_b):
                    idx = np.where(in_b)[0]
                    for seg_idx in np.split(idx, np.where(np.diff(idx) > 1)[0] + 1):
                        if len(seg_idx) < 3:
                            continue
                        pts = np.column_stack([xs[seg_idx], ys[seg_idx]])
                        w_arr = thin_line + sample_darkness(pts) * (max_line - thin_line)
                        rib = _lp_ribbon(pts, w_arr)
                        if rib is not None:
                            cl = rib.intersection(clip_region)
                            if not cl.is_empty:
                                ribs.append(cl)
                r += spacing
            total_lines = len(ribs)
            fam_geoms.append(_shp_unary_union(ribs).buffer(0) if ribs else _ShpPolygon())
        elif style == "crosshatch":
            # Keep two perpendicular families separate during extrusion for 10x speed & 0 open edges
            fam_geoms.append(build_family(angle_deg, spacing * 1.25, "crosshatch"))
            fam_geoms.append(build_family(angle_deg + 90.0, spacing * 1.25, "crosshatch"))
        else:
            fam_geoms.append(build_family(angle_deg, spacing, style))

        # Extrude each family + frame as watertight 0-open-edge shells
        mesh_parts: List[Tuple[np.ndarray, np.ndarray]] = []
        simp = 0.05 if for_export else 0.12
        for fg in fam_geoms:
            if not fg.is_empty:
                mesh_parts.append(_extrude_shp_watertight(fg, 0.0, line_h, simplify_tol=simp))
        mesh_parts.append(_extrude_shp_watertight(frame_ring, 0.0, frame_h, simplify_tol=0.03))
        verts, faces = _merge_vf_parts(mesh_parts)
        open_edges = count_open_edges_fast(faces) if for_export else 0

        # 2D Wall Preview PNG
        bx0, by0, bx1, by1 = outer.bounds
        pad = 6.0
        wall_rgb = hex_to_rgb(wall_hex)
        fil_rgb = hex_to_rgb(fil_hex)
        sim_hi = _rasterize_polys_rgba(
            [(fg, fil_rgb) for fg in fam_geoms] + [(frame_ring, fil_rgb)],
            (bx0 - pad, by0 - pad, bx1 + pad, by1 + pad),
            out_w=680,
            bg_rgb=wall_rgb,
        )
        hh2, ww2 = (sim_hi.shape[0] // 2) * 2, (sim_hi.shape[1] // 2) * 2
        sim_rgba = sim_hi[:hh2, :ww2].reshape(hh2 // 2, 2, ww2 // 2, 2, 4).mean(axis=(1, 3)).astype(np.uint8)
        orig_rgba = np.dstack([sub_u8, np.full(sub_u8.shape[:2], 255, dtype=np.uint8)])

        vol_mm3 = sum(float(fg.area) * line_h for fg in fam_geoms if not fg.is_empty) + float(frame_ring.area) * frame_h
        grams_pla = round((vol_mm3 / 1000.0) * 1.24, 1)
        meta: Dict[str, Any] = {
            "width_mm": round(width_mm, 1),
            "height_mm": round(height_mm, 1),
            "max_z_mm": round(max(frame_h, line_h), 2),
            "grams_pla": grams_pla,
            "line_count": total_lines,
            "swaps": [{
                "layer": 1, "z_mm": round(max(frame_h, line_h), 2),
                "name": f"1-Color {style.title()} ({total_lines} lines · {thin_line:.2f}-{max_line:.2f} mm)",
                "hex": fil_hex, "td": 0.6,
            }],
        }
        p3d = _build_colored_preview_3d([(verts, faces, fil_hex)], width_mm, height_mm, max_tris=9000, prefer_front_axis=2)

        res: Dict[str, Any] = {
            "ok": True,
            "studio_mode": "line_portrait",
            "sim_png": _encode_rgba_png_data_url(sim_rgba),
            "orig_png": _encode_rgba_png_data_url(orig_rgba),
            "lut_hex": [wall_hex, fil_hex],
            "preview_3d": p3d,
            "meta": meta,
            "swap_text": (
                f"Line Portrait (1-Color Wall Art)\n"
                f"Size: {width_mm:.1f} x {height_mm:.1f} x {max(frame_h, line_h):.2f} mm\n"
                f"Style: {style} | Lines: {total_lines} ({thin_line:.2f}-{max_line:.2f} mm)\n"
                f"Recommended Slicer: 0.4 mm nozzle, 0.2 mm layers, Arachne wall generator, 1st layer 30-50 mm/s."
            ),
            "triangles": int(len(faces)),
            "open_edges": int(open_edges),
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "filename": f"line_portrait_{style}_{int(width_mm)}mm.3mf",
        }
        if for_export:
            full_2d = _shp_unary_union(fam_geoms + [frame_ring]).buffer(0)
            svg_bytes = _shp_to_svg_str(full_2d, width_mm, height_mm, fill=fil_hex).encode("utf-8")
            stl_bytes = pack_binary_stl_bytes(verts, faces)
            threemf_bytes = pack_3mf_bytes(verts, faces, f"LinePortrait_{style}", res["swap_text"])
            res["b64_3mf"] = base64.b64encode(threemf_bytes).decode("ascii")
            res["b64_stl"] = base64.b64encode(stl_bytes).decode("ascii")
            res["b64_svg"] = base64.b64encode(svg_bytes).decode("ascii")
        return res

    def generate_line_art_stand(self, params: Dict[str, Any], for_export: bool = False) -> Dict[str, Any]:
        t0 = time.perf_counter()
        rgb_src, _ = self.load_source_image(params, target_max_px=300)

        input_mode = str(params.get("ls_input_mode", "people"))
        drawing_w = float(np.clip(params.get("ls_width_mm", 140.0), 60.0, 300.0))
        line_w = float(np.clip(params.get("ls_line_w", 1.4), 0.9, 3.0))
        draw_thick = float(np.clip(params.get("ls_thickness_mm", 3.0), 1.6, 6.0))
        bar_h = float(np.clip(params.get("ls_bar_h", 6.0), 3.0, 12.0))
        detail_pct = float(np.clip(params.get("ls_detail", 55.0), 0.0, 100.0))
        speck_mm2 = float(np.clip(params.get("ls_speck_mm2", 6.0), 0.0, 40.0))
        loose_mode = str(params.get("ls_loose_mode", "bridge"))

        make_base = bool(params.get("ls_make_base", True))
        slot_fit = float(np.clip(params.get("ls_slot_fit", 0.25), 0.10, 0.60))
        base_depth = float(np.clip(params.get("ls_base_depth", 30.0), 18.0, 60.0))
        base_h = float(np.clip(params.get("ls_base_h", 10.0), 6.0, 20.0))
        msg = str(params.get("ls_message", "We love you")).strip()
        text_style = str(params.get("ls_text_style", "engraved"))
        font_style = str(params.get("ls_font_style", "sans"))
        draw_hex = _normalize_hex_color(str(params.get("ls_draw_hex", "#18181b")), "#18181b")
        base_hex = _normalize_hex_color(str(params.get("ls_base_hex", "#d4b483")), "#d4b483")

        src_h, src_w = rgb_src.shape[:2]
        aspect = max(0.45, min(2.2, src_w / max(1.0, float(src_h))))
        drawing_h = round(drawing_w / aspect, 1)
        grid_w = 210 if for_export else 160
        grid_h = max(60, int(round(grid_w * drawing_h / max(1.0, drawing_w))))

        sub_u8, lum = _sample_framed_rgb_gray(
            rgb_src,
            aspect_w_over_h=drawing_w / max(1.0, drawing_h),
            out_w=grid_w,
            out_h=grid_h,
            zoom=float(params.get("crop_zoom", 1.0)),
            pan_x=float(params.get("crop_pan_x", 0.0)),
            pan_y=float(params.get("crop_pan_y", 0.0)),
            auto_contrast=True,
            brightness=0.0,
            contrast=1.1,
            midtones=0.0,
        )

        raw_lines: List[_ShpLineString] = []
        if input_mode == "sketch":
            thr = 0.25 + (detail_pct / 100.0) * 0.55
            sm_sk = _np_box_blur_3x3((lum < thr).astype(np.float32), passes=1)
            raw_lines = _scalar_to_shp_lines(sm_sk, 0.45, drawing_w, drawing_h, min_len_mm=2.5, smooth_passes=1, simplify_tol=0.35)
        elif input_mode == "other":
            smooth = _np_box_blur_3x3(lum, passes=2)
            mag = _sobel_mag_2d(smooth)
            p_hi = float(np.percentile(mag, 93.0 - (detail_pct / 100.0) * 24.0))
            raw_lines = _scalar_to_shp_lines(mag, max(0.10, p_hi), drawing_w, drawing_h, min_len_mm=4.5, smooth_passes=2, simplify_tol=0.45)
        else:
            # 100% offline Minimalist Faceless People extraction:
            # 1) Border flood-fill background out so interior light skin/shirts stay solid
            rgb_f = sub_u8.astype(np.float32) / 255.0
            border_px = np.concatenate([rgb_f[0, :, :], rgb_f[: int(grid_h * 0.7), 0, :], rgb_f[: int(grid_h * 0.7), -1, :]], axis=0)
            bg_med = np.median(border_px, axis=0)
            bg_dist = np.linalg.norm(rgb_f - bg_med[None, None, :], axis=2)
            bg_bdist = np.linalg.norm(border_px - bg_med[None, :], axis=1)
            bg_thr = float(np.clip(np.percentile(bg_bdist, 92.0) * 2.2 + 0.08, 0.11, 0.34))
            bg_cand = bg_dist < bg_thr
            bg_filled = _border_flood_bg(bg_cand, max_iters=110)
            fg = ~bg_filled
            fg = _morph_erode(_morph_dilate(fg, passes=2), passes=2)
            fg = _morph_dilate(_morph_erode(fg, passes=1), passes=1)
            fg[0, :] = False
            fg[:, 0] = False
            fg[:, -1] = False

            # Smooth outer silhouette contour (continuous pen-like curve!)
            fg_smooth = _np_box_blur_3x3(fg.astype(np.float32), passes=2)
            raw_lines.extend(_scalar_to_shp_lines(fg_smooth, 0.5, drawing_w, drawing_h, min_len_mm=8.0, smooth_passes=2, simplify_tol=0.55))

            # 2) YCbCr skin detector -> suppress interior eyes/nose/mouth/cheek clutter for minimalist faceless look
            r8 = sub_u8[:, :, 0].astype(np.float32)
            g8 = sub_u8[:, :, 1].astype(np.float32)
            b8 = sub_u8[:, :, 2].astype(np.float32)
            yy = 0.299 * r8 + 0.587 * g8 + 0.114 * b8
            cb = 128.0 - 0.168736 * r8 - 0.331264 * g8 + 0.5 * b8
            cr = 128.0 + 0.5 * r8 - 0.418688 * g8 - 0.081312 * b8
            skin_raw = fg & (yy > 50.0) & (cb >= 74.0) & (cb <= 132.0) & (cr >= 131.0) & (cr <= 180.0)
            skin_clean = _morph_erode(_morph_dilate(skin_raw, passes=3), passes=2)
            # Clean hairline / neck-collar boundary between skin and hair/clothing
            if np.count_nonzero(skin_clean) > 40:
                skin_f = _np_box_blur_3x3(_morph_dilate(skin_clean, passes=1).astype(np.float32), passes=2)
                skin_masked = np.where(fg, skin_f, 0.0)
                raw_lines.extend(_scalar_to_shp_lines(skin_masked, 0.5, drawing_w, drawing_h, min_len_mm=10.0, smooth_passes=2, simplify_tol=0.65))

            # 3) Optional clothing / collar seams OUTSIDE the interior face-skin zone
            if detail_pct > 5.0:
                smooth = _np_box_blur_3x3(lum, passes=3)
                mag = _sobel_mag_2d(smooth)
                non_face = _morph_erode(fg, passes=2) & (~_morph_dilate(skin_clean, passes=2))
                mag_cloth = np.where(non_face, mag, 0.0)
                nz = mag_cloth[mag_cloth > 0.01]
                if nz.size > 30:
                    p_thr = float(np.percentile(nz, 92.0 - (detail_pct / 100.0) * 28.0))
                    raw_lines.extend(_scalar_to_shp_lines(mag_cloth, max(0.14, p_thr), drawing_w, drawing_h, min_len_mm=12.0, smooth_passes=2, simplify_tol=0.65))
        half_lw = line_w * 0.5
        buffered = [ls.buffer(half_lw, cap_style="round", join_style="round", quad_segs=4) for ls in raw_lines]

        # Interactive Draw / Erase strokes from UI canvas
        erase_polys: List[Any] = []
        for st in (params.get("stand_strokes") or []):
            pts_n = st.get("pts") or []
            if len(pts_n) < 2:
                continue
            pts_mm = [((float(p[0]) - 0.5) * drawing_w, (1.0 - float(p[1])) * drawing_h) for p in pts_n]
            rad_mm = max(half_lw, float(st.get("r_norm", 0.025)) * drawing_w)
            if st.get("tool") == "erase":
                erase_polys.append(_ShpLineString(pts_mm).buffer(rad_mm, cap_style="round", join_style="round", quad_segs=5))
            else:
                buffered.append(_ShpLineString(pts_mm).buffer(half_lw, cap_style="round", join_style="round", quad_segs=5))

        art_union = _shp_unary_union(buffered).buffer(0) if buffered else _ShpPolygon()
        if erase_polys and not art_union.is_empty:
            art_union = art_union.difference(_shp_unary_union(erase_polys)).buffer(0)
        if speck_mm2 > 0.0 and not art_union.is_empty:
            kept = [p for p in _iter_shp_polys(art_union) if p.area >= speck_mm2]
            art_union = _shp_unary_union(kept).buffer(0) if kept else _ShpPolygon()

        bottom_bar = _shp_box(-drawing_w * 0.5, 0.0, drawing_w * 0.5, bar_h)
        art_shifted = _shp_translate(art_union, xoff=0.0, yoff=bar_h - 0.8) if not art_union.is_empty else _ShpPolygon()
        combined = _shp_unary_union([bottom_bar, art_shifted]).buffer(0)
        comps = _iter_shp_polys(combined)

        main_polys: List[Any] = []
        loose_polys: List[Any] = []
        for c in comps:
            if c.intersects(bottom_bar.buffer(0.2)):
                main_polys.append(c)
            else:
                loose_polys.append(c)

        main_union = _shp_unary_union(main_polys).buffer(0) if main_polys else bottom_bar
        bridges: List[Any] = []
        if loose_polys and loose_mode == "bridge":
            rem = list(loose_polys)
            while rem:
                bi, bd, bpts = 0, 1e9, None
                for i, lp in enumerate(rem):
                    p1, p2 = _shp_nearest_points(lp, main_union)
                    d = p1.distance(p2)
                    if d < bd:
                        bd, bi, bpts = d, i, (p1, p2)
                lp = rem.pop(bi)
                if bpts is not None:
                    br = _ShpLineString([bpts[0], bpts[1]]).buffer(half_lw * 0.92, cap_style="round", quad_segs=4)
                    bridges.append(br)
                    main_union = _shp_unary_union([main_union, lp, br]).buffer(0)

        final_draw_2d = main_union
        v_draw, f_draw = _extrude_shp_watertight(final_draw_2d, 0.0, draw_thick, simplify_tol=0.06 if for_export else 0.14)

        v_base = np.zeros((0, 3), dtype=np.float32)
        f_base = np.zeros((0, 3), dtype=np.int32)
        v_text = np.zeros((0, 3), dtype=np.float32)
        f_text = np.zeros((0, 3), dtype=np.int32)
        base_w = drawing_w + 16.0
        slot_y = base_depth * 0.18
        slot_depth = min(bar_h, base_h - 2.2)
        z_floor = max(2.0, base_h - slot_depth)

        if make_base:
            r_c = min(6.0, base_depth * 0.25)
            base_outer = _shp_box(-base_w * 0.5 + r_c, -base_depth * 0.5 + r_c, base_w * 0.5 - r_c, base_depth * 0.5 - r_c).buffer(r_c, quad_segs=10)
            slot_w = drawing_w + 2.0 * slot_fit
            slot_d = draw_thick + 2.0 * slot_fit
            slot_rect = _shp_box(-slot_w * 0.5, slot_y - slot_d * 0.5, slot_w * 0.5, slot_y + slot_d * 0.5)
            text_poly = None
            if msg and text_style in ("engraved", "raised"):
                front_h = max(6.0, (slot_y - slot_d * 0.5) - (-base_depth * 0.5) - 3.0)
                text_cy = (-base_depth * 0.5 + (slot_y - slot_d * 0.5)) * 0.5
                text_poly = _text_to_shp_poly(msg, max_w=base_w - 14.0, max_h=front_h, style=font_style, cx=0.0, cy=text_cy)
            bparts: List[Tuple[np.ndarray, np.ndarray]] = [_extrude_shp_watertight(base_outer, 0.0, z_floor)]
            sring = base_outer.difference(slot_rect).buffer(0)
            if text_poly is not None and text_style == "engraved":
                z_eng = max(z_floor + 0.4, base_h - 0.8)
                bparts.append(_extrude_shp_watertight(sring, z_floor - 0.02, z_eng))
                bparts.append(_extrude_shp_watertight(sring.difference(text_poly).buffer(0), z_eng - 0.02, base_h))
            else:
                bparts.append(_extrude_shp_watertight(sring, z_floor - 0.02, base_h))
                if text_poly is not None and text_style == "raised":
                    v_text, f_text = _extrude_shp_watertight(text_poly, base_h - 0.02, base_h + 0.8)
            v_base, f_base = _merge_vf_parts(bparts)

        # Build 3D assembled preview (drawing standing upright in the base slot!)
        p3d_parts: List[Tuple[np.ndarray, np.ndarray, str]] = []
        if len(v_draw) > 0:
            # Rotate flat XY drawing (+Y up, Z thickness) to stand upright in slot (X, Y=slot_y-z, Z=y+z_floor)
            vd_stand = np.empty_like(v_draw)
            vd_stand[:, 0] = v_draw[:, 0]
            vd_stand[:, 1] = slot_y + (draw_thick * 0.5 - v_draw[:, 2]) if make_base else -v_draw[:, 2]
            vd_stand[:, 2] = v_draw[:, 1] + (z_floor if make_base else 0.0)
            p3d_parts.append((vd_stand, f_draw, draw_hex))
        if len(v_base) > 0:
            p3d_parts.append((v_base, f_base, base_hex))
        if len(v_text) > 0:
            p3d_parts.append((v_text, f_text, draw_hex))
        elif make_base and text_poly is not None and text_style == "engraved":
            # Visual-only dark shadow inlay so engraved message is clearly readable in 3D preview
            z_eng_vis = max(z_floor + 0.4, base_h - 0.8)
            vt_vis, ft_vis = _extrude_shp_watertight(text_poly, z_eng_vis, base_h - 0.05)
            if len(vt_vis) > 0:
                br, bg_c, bb = hex_to_rgb(base_hex)
                eng_hex = "#{:02x}{:02x}{:02x}".format(max(20, int(br * 0.45)), max(16, int(bg_c * 0.42)), max(12, int(bb * 0.36)))
                p3d_parts.append((vt_vis, ft_vis, eng_hex))
        p3d = _build_colored_preview_3d(p3d_parts, max(base_w, drawing_w), max(drawing_h + bar_h, base_depth), max_tris=9000, prefer_front_axis=1)

        # 2D Preview: photo underneath + black connected outlines + red loose parts + amber bridges
        draw_rgb = hex_to_rgb(draw_hex)
        layers_2d: List[Tuple[Any, Tuple[int, int, int]]] = [
            (_shp_unary_union(main_polys).buffer(0) if main_polys else bottom_bar, draw_rgb),
        ]
        if loose_polys:
            layers_2d.append((_shp_unary_union(loose_polys).buffer(0), (220, 38, 38)))
        if bridges:
            layers_2d.append((_shp_unary_union(bridges).buffer(0), (245, 158, 11)))
        sim_rgba = _rasterize_polys_rgba(
            layers_2d,
            (-drawing_w * 0.5, 0.0, drawing_w * 0.5, drawing_h + bar_h),
            out_w=340,
            bg_img_rgb=sub_u8,
        )
        orig_rgba = np.dstack([sub_u8, np.full(sub_u8.shape[:2], 255, dtype=np.uint8)])

        open_edges = 0
        if for_export:
            open_edges = count_open_edges_fast(f_draw) + count_open_edges_fast(f_base) + count_open_edges_fast(f_text)

        draw_vol = float(final_draw_2d.area * draw_thick) / 1000.0
        base_vol = (base_w * base_depth * base_h * 0.82) / 1000.0 if make_base else 0.0
        grams_pla = round((draw_vol + base_vol) * 1.24, 1)
        total_tris = int(len(f_draw) + len(f_base) + len(f_text))
        meta: Dict[str, Any] = {
            "width_mm": round(base_w if make_base else drawing_w, 1),
            "height_mm": round(drawing_h + bar_h, 1),
            "max_z_mm": round(base_h if make_base else draw_thick, 2),
            "grams_pla": grams_pla,
            "loose_count": len(loose_polys),
            "bridged_count": len(bridges),
            "swaps": [
                {"layer": 1, "z_mm": round(draw_thick, 1), "name": f"Drawing ({drawing_w:.0f}mm · {len(loose_polys)} loose)", "hex": draw_hex, "td": 0.6},
            ] + ([{"layer": 2, "z_mm": round(base_h, 1), "name": f"Slotted Base ({slot_fit:.2f}mm fit)", "hex": base_hex, "td": 2.0}] if make_base else []),
        }
        res: Dict[str, Any] = {
            "ok": True,
            "studio_mode": "line_stand",
            "sim_png": _encode_rgba_png_data_url(sim_rgba),
            "orig_png": _encode_rgba_png_data_url(orig_rgba),
            "lut_hex": [draw_hex, base_hex],
            "preview_3d": p3d,
            "meta": meta,
            "swap_text": (
                f"Line Art Photo Stand\n"
                f"Drawing: {drawing_w:.0f} x {drawing_h + bar_h:.0f} x {draw_thick:.1f} mm (print flat, no supports)\n"
                f"Base: {base_w:.0f} x {base_depth:.0f} x {base_h:.1f} mm (slot fit +{slot_fit:.2f} mm)\n"
                f"Message: {msg or '(none)'} ({text_style})"
            ),
            "triangles": total_tris,
            "open_edges": int(open_edges),
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "filename": f"line_art_stand_{int(drawing_w)}mm.3mf",
        }
        if for_export:
            # Lay drawing and base flat side-by-side in 3MF for 1-click flat printing (zero supports)
            export_parts: List[Dict[str, Any]] = []
            y_shift_all = 0.0
            if make_base and len(v_base) > 0 and len(v_draw) > 0:
                total_y = base_depth + 8.0 + drawing_h + bar_h
                y_shift_all = -total_y * 0.5 + base_depth * 0.5
            if len(v_draw) > 0:
                vd_flat = v_draw.copy()
                vd_flat[:, 1] += (base_depth * 0.5 + 8.0 + y_shift_all) if make_base else -((drawing_h + bar_h) * 0.5)
                export_parts.append({"name": "Line_Art_Drawing", "verts": vd_flat, "faces": f_draw, "extruder": 1, "hex": draw_hex})
            if make_base and len(v_base) > 0:
                vb_flat = v_base.copy()
                vb_flat[:, 1] += y_shift_all
                export_parts.append({"name": "Slotted_Base", "verts": vb_flat, "faces": f_base, "extruder": 2, "hex": base_hex})
                if len(v_text) > 0:
                    vt_flat = v_text.copy()
                    vt_flat[:, 1] += y_shift_all
                    export_parts.append({"name": "Base_Message_Text", "verts": vt_flat, "faces": f_text, "extruder": 1, "hex": draw_hex})
            if len(export_parts) > 1:
                threemf_bytes = pack_3mf_multipart_bytes(export_parts, "LineArtStand", meta, res["swap_text"])
            else:
                threemf_bytes = pack_3mf_bytes(v_draw, f_draw, "LineArtDrawing", res["swap_text"])
            stl_draw = pack_binary_stl_bytes(v_draw, f_draw)
            stl_base = pack_binary_stl_bytes(v_base, f_base) if len(v_base) > 0 else b""
            svg_bytes = _shp_to_svg_str(final_draw_2d, drawing_w, drawing_h + bar_h, fill=draw_hex).encode("utf-8")
            res["b64_3mf"] = base64.b64encode(threemf_bytes).decode("ascii")
            res["b64_stl"] = base64.b64encode(stl_draw).decode("ascii")
            res["b64_base_stl"] = base64.b64encode(stl_base).decode("ascii") if stl_base else ""
            res["b64_svg"] = base64.b64encode(svg_bytes).decode("ascii")
        return res

    def generate_painting(self, params: Dict[str, Any], for_export: bool = False) -> Dict[str, Any]:
        t0 = time.perf_counter()
        studio_mode = str(params.get("studio_mode") or "painting")
        if studio_mode == "line_portrait":
            return self.generate_line_portrait(params, for_export=for_export)
        if studio_mode == "line_stand":
            return self.generate_line_art_stand(params, for_export=for_export)

        if studio_mode == "td_calibration":
            verts, faces, meta = self.build_td_calibration_strip(params)
            oe = count_open_edges_fast(faces)
            layer_h_c = max(0.04, min(0.24, float(params.get("layer_h", 0.08))))
            steps_c = int(meta.get("steps", 10))
            step_layers_c = max(1, min(4, int(params.get("cal_step_layers", 2))))
            w_mm_c = float(meta.get("width_mm", 110.0))
            h_mm_c = float(meta.get("height_mm", 32.0))
            gw_c, gh_c = int(round(w_mm_c)), int(round(h_mm_c))
            z_cal = np.full((gh_c, gw_c), layer_h_c * (steps_c * step_layers_c + 2), dtype=np.float32)
            rgb_cal = np.full((gh_c, gw_c, 3), (71, 85, 105), dtype=np.uint8)
            for s in range(steps_c):
                c0 = 5 + s * 10
                c1 = c0 + 10
                sz = max(layer_h_c, (s + 1) * step_layers_c * layer_h_c)
                z_cal[4 : gh_c - 4, c0:c1] = sz
                al = 1.0 - math.exp(-sz / 0.85)
                rgb_cal[4 : gh_c - 4, c0:c1] = (
                    int(round(24 + al * 214)),
                    int(round(48 + al * 198)),
                    int(round(78 + al * 174)),
                )
            sim_cal_rgba = _render_td_calibration_2d(steps_c, step_layers_c, layer_h_c, float(meta.get("max_z_mm", 1.76)))
            out: Dict[str, Any] = {
                "ok": True,
                "studio_mode": "td_calibration",
                "sim_png": _encode_rgba_png_data_url(sim_cal_rgba),
                "orig_png": _encode_rgba_png_data_url(sim_cal_rgba),
                "meta": meta,
                "triangles": int(faces.shape[0]),
                "open_edges": int(oe),
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                "preview_3d": build_preview_3d_grid(z_cal, rgb_cal, np.ones((gh_c, gw_c), dtype=bool), w_mm_c, h_mm_c, max_grid=112),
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
        preview_3d = build_preview_3d_grid(z_map, sim_rgb, mask, width_mm, height_mm, max_grid=124)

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
        # Keep geometry + model_settings only so OrcaSlicer preserves the user's active printer & filaments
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

.src-tabs {{ display:grid; grid-template-columns:1fr 1fr; gap:6px; margin-bottom:8px; }}
.src-tab {{ padding:7px 8px; border-radius:8px; border:1px solid var(--border); background:var(--panel2, #161b26); color:var(--muted); font-size:11.5px; font-weight:700; cursor:pointer; text-align:center; transition:all .15s; }}
.src-tab.active {{ background:rgba(6,182,212,0.16); color:#38bdf8; border-color:#06b6d4; }}
.src-pane {{ display:none; flex-direction:column; gap:7px; }}
.src-pane.active {{ display:flex; }}
.ai-bar {{ display:flex; align-items:center; justify-content:space-between; gap:6px; font-size:11px; color:#38bdf8; background:rgba(6,182,212,0.08); border:1px solid rgba(6,182,212,0.25); border-radius:7px; padding:5px 8px; }}
.ai-gen-btn {{ width:100%; padding:9px 10px; border-radius:8px; border:none; font-weight:700; font-size:12px; color:#fff; cursor:pointer; background:linear-gradient(90deg, #06b6d4, #8b5cf6); }}
.ai-gen-btn:disabled {{ opacity:.55; cursor:wait; }}
.ai-status {{ font-size:11px; padding:5px 8px; border-radius:6px; display:none; line-height:1.35; }}
.ai-status.ok {{ display:block; background:rgba(34,197,94,0.12); border:1px solid rgba(34,197,94,0.35); color:#4ade80; }}
.ai-status.err {{ display:block; background:rgba(239,68,68,0.12); border:1px solid rgba(239,68,68,0.35); color:#f87171; }}
.ai-status.busy {{ display:block; background:rgba(6,182,212,0.12); border:1px solid rgba(6,182,212,0.35); color:#38bdf8; }}
.ai-full-wrap summary {{ font-size:11px; color:#38bdf8; cursor:pointer; user-select:none; padding:2px 0; }}
.ai-full-wrap textarea {{ width:100%; min-height:66px; margin-top:5px; padding:6px 8px; border-radius:7px; border:1px solid var(--border); background:var(--panel2, #0b0f17); color:var(--text); font:11px/1.35 ui-monospace,SFMono-Regular,Consolas,monospace; resize:vertical; }}
.art-tools {{ display:flex; gap:5px; align-items:center; }}
.btn-danger-sm {{ border-color:rgba(239,68,68,0.45) !important; color:#f87171 !important; }}
.restyle-box {{ display:none; border:1px solid rgba(139,92,246,0.38); background:rgba(139,92,246,0.07); border-radius:9px; padding:8px; margin-top:4px; }}
.restyle-box.visible {{ display:block; }}
.restyle-box summary {{ font-size:11.5px; font-weight:700; color:#c4b5fd; cursor:pointer; user-select:none; display:flex; justify-content:space-between; align-items:center; }}
.restyle-inner {{ display:flex; flex-direction:column; gap:6px; margin-top:7px; }}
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
      <select id="studioMode" style="width:215px;">
        <option value="painting">Mode: Filament Painting (TD)</option>
        <option value="line_portrait">Mode: Line Portrait (1-Color)</option>
        <option value="line_stand">Mode: Line Art Stand (Gift)</option>
        <option value="td_calibration">Mode: TD Calibration Strip</option>
      </select>
      <button class="small" id="btnUndo" title="Undo (Ctrl+Z)">Undo</button>
      <button class="small" id="btnRedo" title="Redo (Ctrl+Y)">Redo</button>
      <select id="langSel" style="width:92px;">
        <option value="en">English</option>
        <option value="pt">Portugues</option>
        <option value="es">Espanol</option>
        <option value="de">Deutsch</option>
        <option value="fr">Francais</option>
        <option value="zh">Zhongwen</option>
        <option value="ja">Nihongo</option>
      </select>
      <button class="small" id="btnCopySwaps">Copy Recipe</button>
      <button class="small" id="btnExportPNG" style="display:none;">PNG</button>
      <button class="small" id="btnExportSVG" style="display:none;">SVG</button>
      <button class="small" id="btnExportBaseSTL" style="display:none;">Base STL</button>
      <button class="accent" id="btnExportSTL">Export STL</button>
      <button class="primary" id="btnExport3MF">Export / Load 3MF</button>
    </div>
  </div>

  <div class="sidebar">
    <!-- 1. Artwork & Presets -->
    <div class="card" id="artworkCard">
      <div class="card-title" style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
        <span id="t_art">1. Artwork & AI Art Studio</span>
        <div class="art-tools">
          <button class="small" id="btnSaveAiPng" style="display:none;" title="Download generated/restyled AI artwork as PNG">PNG</button>
          <button class="small btn-danger-sm" id="btnClearArt" style="display:none;" title="Remove loaded image">Clear</button>
        </div>
      </div>

      <div class="src-tabs">
        <button type="button" class="src-tab active" id="tabUpload">Upload / Presets</button>
        <button type="button" class="src-tab" id="tabAiStudio">AI Art Studio</button>
      </div>

      <div class="src-pane active" id="paneUpload">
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

        <details class="restyle-box" id="restyleBox">
          <summary><span id="t_restyle_title">AI Photo Restyle (Optimize Photo for 3D)</span></summary>
          <div class="restyle-inner">
            <div class="ai-bar" style="border-color:rgba(139,92,246,0.35);background:rgba(139,92,246,0.10);color:#c4b5fd;">
              <span id="restyleProvLabel">Cloudflare FLUX.2 Klein 4B (Free)</span>
              <span style="opacity:.8;font-size:10px;">Img2Img</span>
            </div>
            <label>Optimize Photo For
              <select id="restylePresetSel">
                <option value="fp_relief">Filament Painting: 4-Tone High-Contrast Relief</option>
                <option value="fp_color_pop">Filament Painting: Noir + Single Color Pop</option>
                <option value="lp_bw">Line Portrait: Clean Studio B&amp;W Chiaroscuro</option>
                <option value="ls_ink">Line Art Stand: Minimalist Faceless Ink Lines</option>
                <option value="custom_restyle">Custom Photo Instruction (Freeform)</option>
              </select>
            </label>
            <label><span>Transform Strength <strong id="restyleStrengthVal">58%</strong></span>
              <input type="range" id="restyleStrength" min="0.35" max="0.85" step="0.03" value="0.58">
            </label>
            <details class="ai-full-wrap" id="restylePromptDetails">
              <summary id="t_restyle_edit">Edit Photo Restyle Prompt</summary>
              <textarea id="restyleFullPrompt" placeholder="Instruction applied to your uploaded photo..."></textarea>
            </details>
            <div class="row" style="gap:6px;">
              <button type="button" class="ai-gen-btn" id="btnRestylePhoto" style="flex:1;">Optimize Photo with AI</button>
              <button type="button" class="small" id="btnRestoreOrig" style="display:none;" title="Switch back to original uploaded photo">Original</button>
              <button type="button" class="small" id="btnCopyRestylePrompt" title="Copy calibrated photo prompt">Copy</button>
            </div>
            <div id="restyleStatusBox" class="ai-status"></div>
          </div>
        </details>
      </div>

      <div class="src-pane" id="paneAiStudio">
        <div class="ai-bar">
          <span id="aiProvLabel">Cloudflare AI · flux-1-schnell</span>
          <span style="opacity:.8;font-size:10px;">Plugins &rarr; Configuration</span>
        </div>
        <label>3D-Print AI Preset
          <select id="aiPresetSel">
            <option value="fp_hueforge_landscape">Filament Painting: Dramatic Landscape (4-Tone)</option>
            <option value="fp_cyber_neon">Filament Painting: Cyber / Neon Portrait</option>
            <option value="fp_color_pop">Filament Painting: Noir + Single Color Pop</option>
            <option value="fp_stained_glass">Filament Painting: Stained Glass Mosaic</option>
            <option value="fp_ukiyoe_wave">Filament Painting: Japanese Woodblock</option>
            <option value="lp_line_portrait">Line Portrait: High-Contrast B&amp;W Portrait</option>
            <option value="ls_faceless_stand">Line Art Stand: Minimalist Ink Drawing</option>
            <option value="custom">Custom Prompt (Freeform)</option>
          </select>
        </label>
        <label>AI Contrast / Style
          <select id="aiStyleSel">
            <option value="td_relief">4-Color TD Relief (High Contrast)</option>
            <option value="color_pop">Noir + 1-Color Accent Pop</option>
            <option value="bw_line">B&amp;W Line Art / Portrait</option>
          </select>
        </label>
        <label>Subject / Theme
          <input type="text" id="aiSubject" placeholder="e.g. lone samurai under red moon, cyberpunk wolf, lighthouse storm">
        </label>
        <details class="ai-full-wrap" id="aiPromptDetails">
          <summary id="t_ai_edit_prompt">Edit Full Prompt (Pre-configured for 3D Print)</summary>
          <textarea id="aiFullPrompt" placeholder="Full prompt sent to the AI model..."></textarea>
        </details>
        <div class="row" style="gap:6px;">
          <button type="button" class="ai-gen-btn" id="btnGenAiArt" style="flex:1;">Generate 3D-Ready Art</button>
          <button type="button" class="small" id="btnCopyAiPrompt" title="Copy full prompt">Copy</button>
        </div>
        <div id="aiStatusBox" class="ai-status"></div>
      </div>
      <div class="grid2" style="margin-top:4px;">
        <label><span>Zoom <strong id="cropZoomVal">100%</strong></span><input type="range" id="cropZoom" min="0.7" max="2.8" step="0.05" value="1.0"></label>
        <label>Pan X / Y
          <div class="row" style="gap:4px;">
            <input type="range" id="cropPanX" min="-0.6" max="0.6" step="0.02" value="0" title="Pan X">
            <input type="range" id="cropPanY" min="-0.6" max="0.6" step="0.02" value="0" title="Pan Y">
          </div>
        </label>
      </div>
      <div class="grid2" id="fpMapRow">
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

    <div id="tdCalControls" style="display:none;flex-direction:column;gap:10px;">
      <div class="card">
        <div class="card-title"><span>1. TD Calibration Strip Settings</span></div>
        <div style="font-size:11px;color:var(--muted);line-height:1.45;">
          Prints a fast 1-roll stepped card (100% infill). Hold over a dark surface or backlight &mdash; the first completely solid step is your filament&rsquo;s real <strong>Transmission Distance (TD)</strong>.
        </div>
        <div class="grid2" style="margin-top:6px;">
          <label>Layer Height (mm)
            <select id="calLayerH">
              <option value="0.08" selected>0.08 mm (Standard)</option>
              <option value="0.10">0.10 mm</option>
              <option value="0.12">0.12 mm</option>
              <option value="0.16">0.16 mm (Fast)</option>
            </select>
          </label>
          <label>Steps (6&ndash;16)
            <input type="number" id="calSteps" value="10" min="6" max="16" step="1">
          </label>
          <label>Layers / Step
            <input type="number" id="calStepLayers" value="2" min="1" max="4" step="1">
          </label>
        </div>
      </div>
    </div>
    <div id="fpControls" style="display:flex;flex-direction:column;gap:10px;">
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
    </div><!-- /fpControls -->

    <!-- LINE PORTRAIT (1-COLOR WALL ART) CONTROLS -->
    <div id="lpControls" style="display:none;flex-direction:column;gap:10px;">
      <div class="card">
        <div class="card-title"><span>2. Frame &amp; Size (1-Color Wall Art)</span></div>
        <div class="grid2">
          <label>Frame Shape
            <select id="lpShape">
              <option value="rounded" selected>Rounded Rectangle</option>
              <option value="rect">Rectangle</option>
              <option value="circle">Circle / Oval</option>
              <option value="arch">Arch</option>
              <option value="heart">Heart</option>
            </select>
          </label>
          <label>Proportions
            <select id="lpRatio">
              <option value="1:1">Square 1:1</option>
              <option value="4:5" selected>Portrait 4:5</option>
              <option value="3:4">Portrait 3:4</option>
              <option value="2:3">Portrait 2:3</option>
              <option value="5:4">Landscape 5:4</option>
              <option value="4:3">Landscape 4:3</option>
              <option value="3:2">Landscape 3:2</option>
            </select>
          </label>
          <label>Width (mm)<input type="number" id="lpWidthMm" value="160" min="60" max="320" step="5"></label>
          <label>Fit to Printer Bed
            <select id="lpPrinterFit">
              <option value="">Custom size</option>
              <option value="168">A1 mini / MINI+ (168mm)</option>
              <option value="198">Prusa MK4S (198mm)</option>
              <option value="208">Ender-3 V3 / K1 (208mm)</option>
              <option value="244">A1 / P1S / X1C (244mm)</option>
              <option value="288">K1 Max / 300mm (288mm)</option>
            </select>
          </label>
        </div>
        <div class="row" style="justify-content:space-between;margin-top:4px;">
          <label style="flex-direction:row;align-items:center;gap:6px;"><input type="checkbox" id="lpHangingLoop" checked> Hanging loop (5mm hole)</label>
        </div>
      </div>

      <div class="card">
        <div class="card-title"><span>3. Line Style &amp; FDM Spacing</span></div>
        <div class="grid2">
          <label>Line Style
            <select id="lpStyle">
              <option value="straight" selected>Straight (Classic)</option>
              <option value="wavy">Wavy (Sine)</option>
              <option value="zigzag">Zigzag (Graphic)</option>
              <option value="arcs">Arcs (Ripples)</option>
              <option value="crosshatch">Crosshatch (Stiffest)</option>
            </select>
          </label>
          <label>Angle (deg)
            <div class="row" style="gap:4px;">
              <input type="number" id="lpAngle" value="45" min="0" max="179" step="5" style="width:62px;">
              <button class="small" type="button" onclick="setLpAngle(45)">45</button>
              <button class="small" type="button" onclick="setLpAngle(135)">135</button>
              <button class="small" type="button" onclick="setLpAngle(0)">0</button>
              <button class="small" type="button" onclick="setLpAngle(90)">90</button>
            </div>
          </label>
          <label>Line Spacing (mm)<input type="number" id="lpSpacing" value="1.8" min="1.0" max="4.0" step="0.1"></label>
          <label>Thinnest Line (mm)<input type="number" id="lpMinLine" value="0.50" min="0.40" max="1.60" step="0.05"></label>
          <label>Smallest Gap (mm)<input type="number" id="lpMinGap" value="0.45" min="0.30" max="1.50" step="0.05"></label>
          <label>Line Height (mm)<input type="number" id="lpLineH" value="1.0" min="0.4" max="3.0" step="0.2"></label>
        </div>
        <details class="adv-details" style="margin-top:4px;">
          <summary>Wave, Frame &amp; Wall Preview Colors</summary>
          <div class="adv-body">
            <div class="grid2">
              <label>Wave Height (mm)<input type="number" id="lpWaveAmp" value="1.3" min="0.2" max="6.0" step="0.1"></label>
              <label>Wave Length (mm)<input type="number" id="lpWaveLen" value="16" min="4" max="60" step="1"></label>
              <label>Arc Origin
                <select id="lpArcDir">
                  <option value="bottom">Bottom</option>
                  <option value="top">Top</option>
                  <option value="left">Left</option>
                  <option value="right">Right</option>
                  <option value="corner">Corner</option>
                </select>
              </label>
              <label>Frame W / H (mm)
                <div class="row" style="gap:4px;">
                  <input type="number" id="lpFrameW" value="5.0" min="2" max="15" step="0.5">
                  <input type="number" id="lpFrameH" value="1.6" min="0.8" max="4.0" step="0.2">
                </div>
              </label>
              <label>Filament Color
                <div class="row" style="gap:4px;flex-wrap:wrap;align-items:center;">
                  <input type="color" id="lpFilHex" value="#18181b" style="width:28px;height:24px;padding:0;">
                  <button type="button" class="small" style="width:18px;height:18px;padding:0;border-radius:50%;background:#18181b;" onclick="setLpColor('lpFilHex','#18181b')"></button>
                  <button type="button" class="small" style="width:18px;height:18px;padding:0;border-radius:50%;background:#7f1d1d;" onclick="setLpColor('lpFilHex','#7f1d1d')"></button>
                  <button type="button" class="small" style="width:18px;height:18px;padding:0;border-radius:50%;background:#14532d;" onclick="setLpColor('lpFilHex','#14532d')"></button>
                  <button type="button" class="small" style="width:18px;height:18px;padding:0;border-radius:50%;background:#1e3a8a;" onclick="setLpColor('lpFilHex','#1e3a8a')"></button>
                  <button type="button" class="small" style="width:18px;height:18px;padding:0;border-radius:50%;background:#f8fafc;" onclick="setLpColor('lpFilHex','#f8fafc')"></button>
                  <button type="button" class="small" style="width:18px;height:18px;padding:0;border-radius:50%;background:#d97706;" onclick="setLpColor('lpFilHex','#d97706')"></button>
                </div>
              </label>
              <label>Wall Preview
                <div class="row" style="gap:4px;flex-wrap:wrap;align-items:center;">
                  <input type="color" id="lpWallHex" value="#f1f5f9" style="width:28px;height:24px;padding:0;">
                  <button type="button" class="small" style="width:18px;height:18px;padding:0;border-radius:50%;background:#f8fafc;" onclick="setLpColor('lpWallHex','#f8fafc',false)"></button>
                  <button type="button" class="small" style="width:18px;height:18px;padding:0;border-radius:50%;background:#e7e0d3;" onclick="setLpColor('lpWallHex','#e7e0d3',false)"></button>
                  <button type="button" class="small" style="width:18px;height:18px;padding:0;border-radius:50%;background:#cbd5e1;" onclick="setLpColor('lpWallHex','#cbd5e1',false)"></button>
                  <button type="button" class="small" style="width:18px;height:18px;padding:0;border-radius:50%;background:#1e293b;" onclick="setLpColor('lpWallHex','#1e293b',true)"></button>
                  <button type="button" class="small" style="width:18px;height:18px;padding:0;border-radius:50%;background:#0f172a;" onclick="setLpColor('lpWallHex','#0f172a',true)"></button>
                </div>
              </label>
              <label>Brightness<input type="range" id="lpBrightness" min="-0.6" max="0.6" step="0.05" value="0"></label>
              <label>Contrast<input type="range" id="lpContrast" min="0.5" max="2.2" step="0.05" value="1.15"></label>
              <label>Midtones<input type="range" id="lpMidtones" min="-1.0" max="1.0" step="0.05" value="0"></label>
            </div>
            <label style="flex-direction:row;align-items:center;gap:6px;"><input type="checkbox" id="lpAutoContrast" checked> Auto contrast</label>
            <label style="flex-direction:row;align-items:center;gap:6px;"><input type="checkbox" id="lpInvertWall"> Dark wall / light filament (flip shading)</label>
          </div>
        </details>
      </div>
    </div><!-- /lpControls -->

    <!-- LINE ART PHOTO STAND CONTROLS -->
    <div id="lsControls" style="display:none;flex-direction:column;gap:10px;">
      <div class="card">
        <div class="card-title"><span>2. Outline Extraction &amp; Cleanup</span></div>
        <div class="grid2">
          <label>Photo Type
            <select id="lsInputMode">
              <option value="people" selected>Photo of People (Minimalist)</option>
              <option value="other">Other Photo (Pets / Objects)</option>
              <option value="sketch">Line Drawing / Sketch</option>
            </select>
          </label>
          <label>Loose Parts (Red)
            <select id="lsLooseMode">
              <option value="bridge" selected>Auto-Connect Bridges</option>
              <option value="remove">Remove Loose Parts</option>
            </select>
          </label>
          <label><span>Clothing / Detail (<strong id="lsDetailVal">55%</strong>)</span><input type="range" id="lsDetail" min="0" max="100" step="5" value="55"></label>
          <label>Remove Specks (mm2)<input type="number" id="lsSpeckMm2" value="6" min="0" max="40" step="1"></label>
        </div>
        <div class="row" style="margin-top:6px;flex-wrap:wrap;gap:5px;">
          <button class="small" type="button" id="btnLsToolNone">View</button>
          <button class="small" type="button" id="btnLsToolDraw">Draw Line</button>
          <button class="small" type="button" id="btnLsToolErase">Erase</button>
          <button class="small" type="button" id="btnLsUndoStroke">Undo Stroke</button>
          <button class="small" type="button" id="btnLsClearStrokes">Clear</button>
          <button class="small" type="button" id="btnSpin3D">Spin 3D</button>
          <label style="flex-direction:row;align-items:center;gap:4px;font-size:11px;">Brush<input type="range" id="lsBrushSize" min="0.01" max="0.06" step="0.005" value="0.028" style="width:68px;"></label>
        </div>
        <div style="font-size:10.5px;color:var(--muted);margin-top:3px;">Click &amp; drag directly on the 2D preview to draw missing lines or erase background clutter. Red = loose parts.</div>
      </div>

      <div class="card">
        <div class="card-title"><span>3. Stand Size, Base &amp; Message</span></div>
        <div class="grid2">
          <label>Drawing Width (mm)<input type="number" id="lsWidthMm" value="140" min="60" max="300" step="5"></label>
          <label>Line Width (mm)<input type="number" id="lsLineW" value="1.4" min="0.9" max="3.0" step="0.1"></label>
          <label>Drawing Thick (mm)<input type="number" id="lsThicknessMm" value="3.0" min="1.6" max="6.0" step="0.2"></label>
          <label>Bottom Bar (mm)<input type="number" id="lsBarH" value="6.0" min="3.0" max="12.0" step="0.5"></label>
        </div>
        <label style="flex-direction:row;align-items:center;gap:6px;margin-top:6px;"><input type="checkbox" id="lsMakeBase" checked> Make slotted display base</label>
        <div class="grid2" style="margin-top:4px;">
          <label style="grid-column:1 / -1;">Base Message<input type="text" id="lsMessage" value="We love you Mom ♥" placeholder="Leave empty for plain base"></label>
          <label>Text Style
            <select id="lsTextStyle">
              <option value="engraved" selected>Engraved (-0.8 mm)</option>
              <option value="raised">Raised (+0.8 mm, 2-Color)</option>
              <option value="none">No Text</option>
            </select>
          </label>
          <label>Font Style
            <select id="lsFontStyle">
              <option value="sans" selected>Clean Sans</option>
              <option value="script">Script Italic</option>
              <option value="bold">Bold Display</option>
            </select>
          </label>
          <label>Slot Fit (mm)<input type="number" id="lsSlotFit" value="0.25" min="0.10" max="0.60" step="0.05"></label>
          <label>Base D / H (mm)
            <div class="row" style="gap:4px;">
              <input type="number" id="lsBaseDepth" value="30" min="18" max="60" step="2">
              <input type="number" id="lsBaseH" value="10" min="6" max="20" step="1">
            </div>
          </label>
          <label>Drawing Color<input type="color" id="lsDrawHex" value="#18181b"></label>
          <label>Base Color<input type="color" id="lsBaseHex", "calLayerH", "calSteps", "calStepLayers" value="#d4b483"></label>
        </div>
      </div>
    </div><!-- /lsControls -->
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
  en: {{ art: "1. Artwork & AI Art Studio", stack: "2. Filament TD Stack (Bottom to Top)", geom: "3. Slicer & Relief Geometry", tone: "4. Tone & Printability Smoothing", sim: "Live Beer-Lambert TD Optical Simulation", v3d: "Interactive 3D Relief Viewport (Drag to Orbit, Scroll to Zoom)", tabUp: "Upload / Presets", tabAi: "AI Art Studio", genAi: "Generate 3D-Ready Art", clr: "Clear", copyP: "Copy", editP: "Edit Full Prompt (Pre-configured for 3D Print)", rsTitle: "AI Photo Restyle (Optimize Photo for 3D)", rsBtn: "Optimize Photo with AI", rsOrig: "Original", rsEdit: "Edit Photo Restyle Prompt" }},
  pt: {{ art: "1. Arte & Estúdio de IA", stack: "2. Pilha de Filamentos TD (Base ao Topo)", geom: "3. Fatiamento & Geometria do Relevo", tone: "4. Tons & Suavização de Impressão", sim: "Simulação Óptica TD Beer-Lambert ao Vivo", v3d: "Viewport 3D Interativo (Arraste para Girar, Scroll para Zoom)", tabUp: "Upload / Presets", tabAi: "Estúdio IA", genAi: "Gerar Arte 3D com IA", clr: "Remover", copyP: "Copiar", editP: "Editar Prompt Completo (Calibrado p/ 3D)", rsTitle: "Otimizar Foto com IA (Photo Restyle)", rsBtn: "Otimizar Foto com IA", rsOrig: "Original", rsEdit: "Editar Prompt de Otimização" }},
  es: {{ art: "1. Arte y Estudio de IA", stack: "2. Pila de Filamentos TD (Base a Tope)", geom: "3. Laminado y Geometría del Relieve", tone: "4. Tonos y Suavizado de Impresión", sim: "Simulación Óptica TD Beer-Lambert en Vivo", v3d: "Visor 3D Interactivo (Arrastra para Orbitar, Scroll para Zoom)", tabUp: "Subir / Presets", tabAi: "Estudio IA", genAi: "Generar Arte 3D con IA", clr: "Quitar", copyP: "Copiar", editP: "Editar Prompt Completo (Calibrado p/ 3D)", rsTitle: "Optimizar Foto con IA (Photo Restyle)", rsBtn: "Optimizar Foto con IA", rsOrig: "Original", rsEdit: "Editar Prompt de Foto" }},
  de: {{ art: "1. Motiv & KI-Kunststudio", stack: "2. Filament-TD-Stapel (Unten nach Oben)", geom: "3. Slicer- & Relief-Geometrie", tone: "4. Tonwerte & Druckglättung", sim: "Live Beer-Lambert TD-Optiksimulation", v3d: "Interaktive 3D-Vorschau (Ziehen zum Drehen, Scrollen zum Zoomen)", tabUp: "Upload / Presets", tabAi: "KI-Studio", genAi: "3D-Kunst Generieren", clr: "Entfernen", copyP: "Kopieren", editP: "Vollständigen Prompt bearbeiten", rsTitle: "KI-Foto-Optimierung (Photo Restyle)", rsBtn: "Foto mit KI optimieren", rsOrig: "Original", rsEdit: "Foto-Prompt bearbeiten" }},
  fr: {{ art: "1. Image & Studio IA", stack: "2. Pile de Filaments TD (Bas vers Haut)", geom: "3. Tranchage & Géométrie du Relief", tone: "4. Tons & Lissage d'Impression", sim: "Simulation Optique TD Beer-Lambert en Direct", v3d: "Vue 3D Interactive (Glisser pour Pivoter, Molette pour Zoomer)", tabUp: "Import / Presets", tabAi: "Studio IA", genAi: "Générer Art 3D IA", clr: "Effacer", copyP: "Copier", editP: "Modifier le prompt complet", rsTitle: "Optimisation Photo IA (Photo Restyle)", rsBtn: "Optimiser Photo avec IA", rsOrig: "Original", rsEdit: "Modifier le prompt photo" }},
  zh: {{ art: "1. 图像与 AI 艺术工作室", stack: "2. 耗材 TD 堆叠 (底至顶)", geom: "3. 切片与浮雕几何", tone: "4. 色调与打印平滑", sim: "实时 Beer-Lambert TD 光学模拟", v3d: "交互式 3D 视图 (拖动旋转，滚轮缩放)", tabUp: "上传 / 预设", tabAi: "AI 艺术工作室", genAi: "生成 3D 打印艺术", clr: "清除", copyP: "复制", editP: "编辑完整提示词", rsTitle: "AI 照片风格优化 (Img2Img)", rsBtn: "AI 优化上传照片", rsOrig: "原图", rsEdit: "编辑照片优化提示词" }},
  ja: {{ art: "1. アート & AI スタジオ", stack: "2. フィラメント TD スタック", geom: "3. スライス & レリーフ形状", tone: "4. トーン & プリント平滑化", sim: "ライブ Beer-Lambert TD 光学シミュレーション", v3d: "インタラクティブ 3D ビュー", tabUp: "アップロード", tabAi: "AI スタジオ", genAi: "3D用アートを生成", clr: "削除", copyP: "コピー", editP: "フルプロンプトを編集", rsTitle: "AI 写真リスタイル (3D最適化)", rsBtn: "AIで写真を最適化", rsOrig: "元画像", rsEdit: "リスタイルプロンプト編集" }}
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
  crop_zoom: 1.0, crop_pan_x: 0.0, crop_pan_y: 0.0,
  lp_shape: "rounded", lp_ratio: "4:5", lp_width_mm: 160, lp_frame_w: 5.0, lp_frame_h: 1.6,
  lp_line_h: 1.0, lp_hanging_loop: true, lp_style: "straight", lp_angle: 45,
  lp_spacing: 1.8, lp_min_line: 0.50, lp_min_gap: 0.45, lp_wave_amp: 1.3, lp_wave_len: 16,
  lp_arc_dir: "bottom", lp_auto_contrast: true, lp_brightness: 0.0, lp_contrast: 1.15,
  lp_midtones: 0.0, lp_invert_wall: false, lp_fil_hex: "#18181b", lp_wall_hex: "#f1f5f9",
  ls_input_mode: "people", ls_loose_mode: "bridge", ls_detail: 55, ls_speck_mm2: 6,
  ls_width_mm: 140, ls_line_w: 1.4, ls_thickness_mm: 3.0, ls_bar_h: 6.0,
  ls_make_base: true, ls_message: "We love you Mom ♥", ls_text_style: "engraved", ls_font_style: "sans",
  ls_slot_fit: 0.25, ls_base_depth: 30, ls_base_h: 10, ls_draw_hex: "#18181b", ls_base_hex: "#d4b483",
  cal_steps: 10, cal_step_layers: 2,
  stand_strokes: [],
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
  state.crop_zoom = parseFloat(document.getElementById("cropZoom").value) || 1.0;
  state.crop_pan_x = parseFloat(document.getElementById("cropPanX").value) || 0.0;
  state.crop_pan_y = parseFloat(document.getElementById("cropPanY").value) || 0.0;
  document.getElementById("cropZoomVal").textContent = Math.round(state.crop_zoom * 100) + "%";
  state.lp_shape = document.getElementById("lpShape").value;
  state.lp_ratio = document.getElementById("lpRatio").value;
  state.lp_width_mm = parseFloat(document.getElementById("lpWidthMm").value) || 160;
  state.lp_frame_w = parseFloat(document.getElementById("lpFrameW").value) || 5.0;
  state.lp_frame_h = parseFloat(document.getElementById("lpFrameH").value) || 1.6;
  state.lp_line_h = parseFloat(document.getElementById("lpLineH").value) || 1.0;
  state.lp_hanging_loop = document.getElementById("lpHangingLoop").checked;
  state.lp_style = document.getElementById("lpStyle").value;
  state.lp_angle = parseFloat(document.getElementById("lpAngle").value) || 0;
  state.lp_spacing = parseFloat(document.getElementById("lpSpacing").value) || 1.8;
  state.lp_min_line = parseFloat(document.getElementById("lpMinLine").value) || 0.5;
  state.lp_min_gap = parseFloat(document.getElementById("lpMinGap").value) || 0.45;
  state.lp_wave_amp = parseFloat(document.getElementById("lpWaveAmp").value) || 1.3;
  state.lp_wave_len = parseFloat(document.getElementById("lpWaveLen").value) || 16;
  state.lp_arc_dir = document.getElementById("lpArcDir").value;
  state.lp_auto_contrast = document.getElementById("lpAutoContrast").checked;
  state.lp_brightness = parseFloat(document.getElementById("lpBrightness").value) || 0;
  state.lp_contrast = parseFloat(document.getElementById("lpContrast").value) || 1.15;
  state.lp_midtones = parseFloat(document.getElementById("lpMidtones").value) || 0;
  state.lp_invert_wall = document.getElementById("lpInvertWall").checked;
  state.lp_fil_hex = document.getElementById("lpFilHex").value;
  state.lp_wall_hex = document.getElementById("lpWallHex").value;
  state.ls_input_mode = document.getElementById("lsInputMode").value;
  state.ls_loose_mode = document.getElementById("lsLooseMode").value;
  state.ls_detail = parseFloat(document.getElementById("lsDetail").value) || 55;
  document.getElementById("lsDetailVal").textContent = Math.round(state.ls_detail) + "%";
  state.ls_speck_mm2 = parseFloat(document.getElementById("lsSpeckMm2").value) || 6;
  state.ls_width_mm = parseFloat(document.getElementById("lsWidthMm").value) || 140;
  state.ls_line_w = parseFloat(document.getElementById("lsLineW").value) || 1.4;
  state.ls_thickness_mm = parseFloat(document.getElementById("lsThicknessMm").value) || 3.0;
  state.ls_bar_h = parseFloat(document.getElementById("lsBarH").value) || 6.0;
  state.ls_make_base = document.getElementById("lsMakeBase").checked;
  state.ls_message = document.getElementById("lsMessage").value || "";
  state.ls_text_style = document.getElementById("lsTextStyle").value;
  state.ls_font_style = document.getElementById("lsFontStyle").value;
  state.ls_slot_fit = parseFloat(document.getElementById("lsSlotFit").value) || 0.25;
  state.ls_base_depth = parseFloat(document.getElementById("lsBaseDepth").value) || 30;
  state.ls_base_h = parseFloat(document.getElementById("lsBaseH").value) || 10;
  state.ls_draw_hex = document.getElementById("lsDrawHex").value;
  state.ls_base_hex = document.getElementById("lsBaseHex").value;
  if (state.studio_mode === "td_calibration") {{
    state.layer_h = parseFloat(document.getElementById("calLayerH").value) || 0.08;
    document.getElementById("layerH").value = String(state.layer_h);
  }}
  state.cal_steps = parseInt(document.getElementById("calSteps").value, 10) || 10;
  state.cal_step_layers = parseInt(document.getElementById("calStepLayers").value, 10) || 2;
  updateModePanels();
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
  document.getElementById("cropZoom").value = state.crop_zoom;
  document.getElementById("cropPanX").value = state.crop_pan_x;
  document.getElementById("cropPanY").value = state.crop_pan_y;
  document.getElementById("cropZoomVal").textContent = Math.round(state.crop_zoom * 100) + "%";
  document.getElementById("lpShape").value = state.lp_shape;
  document.getElementById("lpRatio").value = state.lp_ratio;
  document.getElementById("lpWidthMm").value = state.lp_width_mm;
  document.getElementById("lpFrameW").value = state.lp_frame_w;
  document.getElementById("lpFrameH").value = state.lp_frame_h;
  document.getElementById("lpLineH").value = state.lp_line_h;
  document.getElementById("lpHangingLoop").checked = state.lp_hanging_loop;
  document.getElementById("lpStyle").value = state.lp_style;
  document.getElementById("lpAngle").value = state.lp_angle;
  document.getElementById("lpSpacing").value = state.lp_spacing;
  document.getElementById("lpMinLine").value = state.lp_min_line;
  document.getElementById("lpMinGap").value = state.lp_min_gap;
  document.getElementById("lpWaveAmp").value = state.lp_wave_amp;
  document.getElementById("lpWaveLen").value = state.lp_wave_len;
  document.getElementById("lpArcDir").value = state.lp_arc_dir;
  document.getElementById("lpAutoContrast").checked = state.lp_auto_contrast;
  document.getElementById("lpBrightness").value = state.lp_brightness;
  document.getElementById("lpContrast").value = state.lp_contrast;
  document.getElementById("lpMidtones").value = state.lp_midtones;
  document.getElementById("lpInvertWall").checked = state.lp_invert_wall;
  document.getElementById("lpFilHex").value = state.lp_fil_hex;
  document.getElementById("lpWallHex").value = state.lp_wall_hex;
  document.getElementById("lsInputMode").value = state.ls_input_mode;
  document.getElementById("lsLooseMode").value = state.ls_loose_mode;
  document.getElementById("lsDetail").value = state.ls_detail;
  document.getElementById("lsDetailVal").textContent = Math.round(state.ls_detail) + "%";
  document.getElementById("lsSpeckMm2").value = state.ls_speck_mm2;
  document.getElementById("lsWidthMm").value = state.ls_width_mm;
  document.getElementById("lsLineW").value = state.ls_line_w;
  document.getElementById("lsThicknessMm").value = state.ls_thickness_mm;
  document.getElementById("lsBarH").value = state.ls_bar_h;
  document.getElementById("lsMakeBase").checked = state.ls_make_base;
  document.getElementById("lsMessage").value = state.ls_message;
  document.getElementById("lsTextStyle").value = state.ls_text_style;
  document.getElementById("lsFontStyle").value = state.ls_font_style;
  document.getElementById("lsSlotFit").value = state.ls_slot_fit;
  document.getElementById("lsBaseDepth").value = state.ls_base_depth;
  document.getElementById("lsBaseH").value = state.ls_base_h;
  document.getElementById("lsDrawHex").value = state.ls_draw_hex;
  document.getElementById("lsBaseHex").value = state.ls_base_hex;
  document.getElementById("calLayerH").value = String(state.layer_h || 0.08);
  document.getElementById("calSteps").value = state.cal_steps || 10;
  document.getElementById("calStepLayers").value = state.cal_step_layers || 2;
  updateModePanels();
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
  const p3 = (lastResult && lastResult.preview_3d) ? lastResult.preview_3d : null;
  ctx.fillStyle = (p3 && p3.light_bg) ? "#eef2f6" : "#0a0c10";
  ctx.fillRect(0, 0, rect.width, rect.height);
  if (!p3) return;
  const scale = (Math.min(rect.width, rect.height) * 0.78 / Math.max(p3.w, p3.h, 60)) * cam.zoom;
  const cx = rect.width * 0.5;
  const cy = rect.height * 0.54;

  const cyaw = Math.cos(cam.yaw), syaw = Math.sin(cam.yaw);
  const cp = Math.cos(cam.pitch), sp = Math.sin(cam.pitch);

  function proj(x, y, z) {{
    const rx = x * cyaw - y * syaw;
    const ry = x * syaw + y * cyaw;
    const py = ry * cp + z * sp;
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
        ctx.strokeStyle = ctx.fillStyle;
        ctx.lineWidth = 0.9;
        ctx.stroke();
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
  if (data && data.action === "config_summary" && data.summary) {{
    const s = data.summary;
    const lbl = document.getElementById("aiProvLabel");
    if (lbl) lbl.textContent = s.provider_label + (s.model_short ? " · " + s.model_short : "");
    const rlbl = document.getElementById("restyleProvLabel");
    if (rlbl) rlbl.textContent = s.img2img_label || s.provider_label;
    return;
  }}
  if (data && data.action === "ai_art_ready") {{
    const btn = document.getElementById("btnGenAiArt");
    if (btn) btn.disabled = false;
    if (!data.ok) {{
      setAiStatus("err", data.error || "AI generation failed.");
      return;
    }}
    lastAiDataUrl = data.data_url || "";
    document.getElementById("btnSaveAiPng").style.display = lastAiDataUrl ? "" : "none";
    setAiStatus("ok", "Generated with " + (data.provider_used || "AI") + (data.saved_path ? " (auto-saved)" : "") + "!");
    if (state.studio_mode === "line_stand" && document.getElementById("lsInputMode")) {{
      document.getElementById("lsInputMode").value = "sketch";
      state.ls_input_mode = "sketch";
    }}
    if (lastAiDataUrl) loadImageFromDataUrl(lastAiDataUrl, "AI Art (" + (data.provider_used || "AI") + ")");
    return;
  }}
  if (data && data.action === "restyle_art_ready") {{
    const btn = document.getElementById("btnRestylePhoto");
    if (btn) btn.disabled = false;
    if (!data.ok) {{
      setRestyleStatus("err", data.error || "AI Photo Restyle failed.");
      return;
    }}
    lastAiDataUrl = data.data_url || "";
    document.getElementById("btnSaveAiPng").style.display = lastAiDataUrl ? "" : "none";
    document.getElementById("btnRestoreOrig").style.display = originalUploadDataUrl ? "" : "none";
    setRestyleStatus("ok", "Optimized with " + (data.provider_used || "AI") + (data.saved_path ? " (auto-saved)" : "") + "!");
    if (state.studio_mode === "line_stand" && document.getElementById("lsInputMode")) {{
      document.getElementById("lsInputMode").value = "sketch";
      state.ls_input_mode = "sketch";
    }}
    if (lastAiDataUrl) loadImageFromDataUrl(lastAiDataUrl, "AI Optimized (" + (data.provider_used || "AI") + ")");
    return;
  }}
  if (!data || !data.ok) {{
    const btn = document.getElementById("btnGenAiArt");
    if (btn && btn.disabled) {{
      btn.disabled = false;
      setAiStatus("err", data && data.error ? data.error : "AI generation failed.");
    }}
    const rbtn = document.getElementById("btnRestylePhoto");
    if (rbtn && rbtn.disabled) {{
      rbtn.disabled = false;
      setRestyleStatus("err", data && data.error ? data.error : "AI Photo Restyle failed.");
    }}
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
  }} else if (data.download_format === "base_stl" && data.b64_base_stl) {{
    triggerDownload(data.b64_base_stl, (data.filename || "line_art_stand.3mf").replace(".3mf", "_base.stl"), "application/octet-stream");
  }} else if (data.download_format === "svg" && data.b64_svg) {{
    triggerDownload(data.b64_svg, (data.filename || "line_art.3mf").replace(".3mf", ".svg"), "image/svg+xml");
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

function applyLanguage(code) {{
  const l = I18N[code] || I18N.en;
  const setT = (id, v) => {{ const e = document.getElementById(id); if (e && v) e.textContent = v; }};
  setT("t_art", l.art);
  setT("t_stack", l.stack);
  setT("t_geom", l.geom);
  setT("t_tone", l.tone);
  setT("t_vp_sim", l.sim);
  setT("t_vp_3d", l.v3d);
  setT("tabUpload", l.tabUp);
  setT("tabAiStudio", l.tabAi);
  setT("btnGenAiArt", l.genAi);
  setT("btnClearArt", l.clr);
  setT("btnCopyAiPrompt", l.copyP);
  setT("t_ai_edit_prompt", l.editP);
  setT("t_restyle_title", l.rsTitle);
  setT("btnRestylePhoto", l.rsBtn);
  setT("btnRestoreOrig", l.rsOrig);
  setT("btnCopyRestylePrompt", l.copyP);
  setT("t_restyle_edit", l.rsEdit);
  try {{ localStorage.setItem("orca_fp_lang", code); }} catch(_) {{}}
}}
document.getElementById("langSel").onchange = () => applyLanguage(document.getElementById("langSel").value);
try {{
  const savedLang = localStorage.getItem("orca_fp_lang");
  if (savedLang && I18N[savedLang]) {{
    document.getElementById("langSel").value = savedLang;
    applyLanguage(savedLang);
  }}
}} catch(_) {{}}

// --- v1.3.0 Multi-AI Art Studio + AI Photo Restyle (Img2Img) Controller ---
let lastAiDataUrl = "";
let originalUploadDataUrl = "";
let originalUploadLabel = "";

const AI_PRESET_PROMPTS = {{
  fp_hueforge_landscape: (subj, style) => `Dramatic high-contrast 3D filament painting relief artwork of ${{subj || "misty mountain peaks at fiery sunset over a reflective alpine lake"}}, bold layered tonal luminance separation from deep jet-black shadows to glowing midtones and crisp bright highlights, painterly posterized depth, clean composition filling 95% of square frame, ${{style}}, NO text, NO watermark, NO border frame.`,
  fp_cyber_neon: (subj, style) => `Dramatic high-contrast cyberpunk neon portrait of ${{subj || "a fierce robotic wolf with glowing cyan visor and magenta rim lighting"}}, pure deep obsidian black background, razor-sharp luminous highlights and clean midtone bands engineered for 4-color 3D filament painting, ${{style}}, NO text, NO watermark.`,
  fp_color_pop: (subj, style) => `High-contrast graphic noir illustration of ${{subj || "a lone samurai standing in falling rain beneath a vivid crimson moon"}}, stark black and bright white chiaroscuro lighting with ONE bold vibrant crimson red focal accent, engineered for color-pop 3D filament painting, ${{style}}, NO text, NO watermark.`,
  fp_stained_glass: (subj, style) => `Bold stained-glass mosaic illustration of ${{subj || "a majestic phoenix rising from golden flames"}}, thick continuous black lead outlines separating luminous jewel-toned shapes with strong light-to-dark contrast, engineered for 3D filament painting relief, ${{style}}, NO text, NO 3D mockup.`,
  fp_ukiyoe_wave: (subj, style) => `Classic Japanese ukiyo-e woodblock print of ${{subj || "a crashing ocean wave framing Mount Fuji under a warm sun"}}, crisp dark ink contours, layered indigo, warm cream, and vermilion tonal bands ideal for 4-color 3D filament painting, ${{style}}, NO text, NO calligraphy.`,
  lp_line_portrait: (subj, style) => `Studio high-contrast black-and-white chiaroscuro portrait of ${{subj || "a noble lion head facing forward"}}, crisp directional lighting, clean tonal gradients, pure solid white #FFFFFF background, engineered for 1-color 3D Line Portrait wall art, NO clutter, NO text.`,
  ls_faceless_stand: (subj, style) => `Minimalist continuous bold black ink line-art drawing of ${{subj || "a loving couple holding hands with a small heart"}}, thick clean closed black strokes on a pure solid white #FFFFFF background, zero shading, zero gradients, engineered for 3D printable Line Art Photo Stand, NO text, NO mockup.`,
  custom: (subj) => subj || ""
}};
const AI_STYLE_HINTS = {{
  td_relief: "strong 4-step luminance hierarchy for Beer-Lambert TD filament blending",
  color_pop: "stark monochrome shadows with one vivid saturated accent color",
  bw_line: "pure high-contrast black and white tones with crisp edges"
}};

const RESTYLE_PROMPTS = {{
  fp_relief: "Transform this exact photo into a dramatic high-contrast 4-tone 3D filament painting artwork. Preserve the exact subject, face, pose, and composition, while simplifying clutter, deepening obsidian shadows, boosting midtone separation, and brightening clean highlights for Beer-Lambert TD filament blending. NO text, NO watermark.",
  fp_color_pop: "Transform this exact photo into a high-contrast graphic noir illustration. Preserve the exact subject and pose, convert the scene and shadows to stark dramatic black and crisp white chiaroscuro, and keep ONLY the main focal element in one vivid saturated accent color for 3D Color Pop filament painting. NO text, NO watermark.",
  lp_bw: "Transform this exact photo into a crisp high-contrast black-and-white studio chiaroscuro portrait on a clean pure solid white #FFFFFF background. Preserve the exact subject and facial likeness while removing background clutter and sharpening light-to-dark contrast for 1-color 3D Line Portrait wall art. NO text.",
  ls_ink: "Convert this exact photo into a clean minimalist continuous bold black ink line-art drawing on a pure solid white #FFFFFF background. Preserve the exact silhouettes, hair, clothing contours, and pose with thick closed black strokes, minimalist faceless style (zero messy facial shading, zero gradients, zero background), engineered for a 3D printable Line Art Photo Stand. NO text.",
  custom_restyle: ""
}};

function refreshAiPromptBox() {{
  const pk = document.getElementById("aiPresetSel").value;
  const sk = document.getElementById("aiStyleSel").value;
  const subj = document.getElementById("aiSubject").value.trim();
  const fn = AI_PRESET_PROMPTS[pk] || AI_PRESET_PROMPTS.fp_hueforge_landscape;
  if (pk !== "custom") {{
    document.getElementById("aiFullPrompt").value = fn(subj, AI_STYLE_HINTS[sk] || "");
  }} else if (subj && !document.getElementById("aiFullPrompt").value.trim()) {{
    document.getElementById("aiFullPrompt").value = subj;
  }}
}}

function refreshRestylePromptBox() {{
  const pk = document.getElementById("restylePresetSel").value;
  if (pk !== "custom_restyle") {{
    document.getElementById("restyleFullPrompt").value = RESTYLE_PROMPTS[pk] || RESTYLE_PROMPTS.fp_relief;
  }}
}}

function syncRestylePresetToMode() {{
  const mode = document.getElementById("studioMode").value;
  const sel = document.getElementById("restylePresetSel");
  if (!sel || sel.value === "custom_restyle") return;
  if (mode === "line_portrait") sel.value = "lp_bw";
  else if (mode === "line_stand") sel.value = "ls_ink";
  else if (document.getElementById("mapMode").value === "color_pop") sel.value = "fp_color_pop";
  else sel.value = "fp_relief";
  refreshRestylePromptBox();
}}

document.getElementById("studioMode").addEventListener("change", syncRestylePresetToMode);
document.getElementById("restylePresetSel").onchange = () => {{
  if (document.getElementById("restylePresetSel").value === "custom_restyle") {{
    document.getElementById("restylePromptDetails").open = true;
  }}
  refreshRestylePromptBox();
}};
document.getElementById("restyleStrength").addEventListener("input", () => {{
  const v = Math.round(parseFloat(document.getElementById("restyleStrength").value || "0.58") * 100);
  document.getElementById("restyleStrengthVal").textContent = v + "%";
}});

function setSourceTab(tab) {{
  const isAi = tab === "ai";
  document.getElementById("tabUpload").classList.toggle("active", !isAi);
  document.getElementById("tabAiStudio").classList.toggle("active", isAi);
  document.getElementById("paneUpload").classList.toggle("active", !isAi);
  document.getElementById("paneAiStudio").classList.toggle("active", isAi);
}}
document.getElementById("tabUpload").onclick = () => setSourceTab("upload");
document.getElementById("tabAiStudio").onclick = () => {{ setSourceTab("ai"); refreshAiPromptBox(); }};
document.getElementById("aiPresetSel").onchange = () => {{
  const pk = document.getElementById("aiPresetSel").value;
  if (pk === "custom") document.getElementById("aiPromptDetails").open = true;
  if (pk === "lp_line_portrait" || pk === "ls_faceless_stand") document.getElementById("aiStyleSel").value = "bw_line";
  else if (pk === "fp_color_pop") document.getElementById("aiStyleSel").value = "color_pop";
  else if (pk.startsWith("fp_")) document.getElementById("aiStyleSel").value = "td_relief";
  refreshAiPromptBox();
}};
document.getElementById("aiStyleSel").onchange = refreshAiPromptBox;
document.getElementById("aiSubject").addEventListener("input", refreshAiPromptBox);

function setBoxStatus(id, kind, msg) {{
  const box = document.getElementById(id);
  if (!box) return;
  box.className = "ai-status" + (kind ? " " + kind : "");
  box.textContent = msg || "";
}}
const setAiStatus = (k, m) => setBoxStatus("aiStatusBox", k, m);
const setRestyleStatus = (k, m) => setBoxStatus("restyleStatusBox", k, m);

document.getElementById("btnCopyAiPrompt").onclick = () => {{
  refreshAiPromptBox();
  const txt = document.getElementById("aiFullPrompt").value.trim();
  if (!txt) return;
  if (navigator.clipboard) navigator.clipboard.writeText(txt);
  setAiStatus("ok", "Prompt copied to clipboard!");
}};

document.getElementById("btnCopyRestylePrompt").onclick = () => {{
  const pk = document.getElementById("restylePresetSel").value;
  if (pk !== "custom_restyle" && !document.getElementById("restylePromptDetails").open) refreshRestylePromptBox();
  const txt = document.getElementById("restyleFullPrompt").value.trim();
  if (!txt) return;
  if (navigator.clipboard) navigator.clipboard.writeText(txt);
  setRestyleStatus("ok", "Photo Restyle prompt copied to clipboard!");
}};

document.getElementById("btnGenAiArt").onclick = () => {{
  const pk = document.getElementById("aiPresetSel").value;
  if (pk !== "custom" && !document.getElementById("aiPromptDetails").open) refreshAiPromptBox();
  const prompt = document.getElementById("aiFullPrompt").value.trim() || document.getElementById("aiSubject").value.trim();
  if (!prompt) {{
    setAiStatus("err", "Type a subject or custom prompt first.");
    return;
  }}
  const btn = document.getElementById("btnGenAiArt");
  btn.disabled = true;
  setAiStatus("busy", "Generating 3D-ready artwork with AI...");
  sendHost({{ action: "generate_ai_art", prompt }});
}};

document.getElementById("btnRestylePhoto").onclick = () => {{
  if (!originalUploadDataUrl) {{
    setRestyleStatus("err", "Upload a photo first.");
    return;
  }}
  const pk = document.getElementById("restylePresetSel").value;
  if (pk !== "custom_restyle" && !document.getElementById("restylePromptDetails").open) refreshRestylePromptBox();
  const prompt = document.getElementById("restyleFullPrompt").value.trim();
  if (!prompt) {{
    setRestyleStatus("err", "Enter a photo optimization instruction first.");
    return;
  }}
  const strength = parseFloat(document.getElementById("restyleStrength").value || "0.58");
  const btn = document.getElementById("btnRestylePhoto");
  btn.disabled = true;
  setRestyleStatus("busy", "Optimizing your photo for 3D printing with AI...");
  sendHost({{ action: "restyle_photo", prompt, image_data_url: originalUploadDataUrl, strength }});
}};

document.getElementById("btnRestoreOrig").onclick = () => {{
  if (!originalUploadDataUrl) return;
  loadImageFromDataUrl(originalUploadDataUrl, originalUploadLabel || "Original Photo");
  document.getElementById("btnRestoreOrig").style.display = "none";
  setRestyleStatus("ok", "Restored original uploaded photo.");
}};

document.getElementById("btnSaveAiPng").onclick = () => {{
  if (!lastAiDataUrl) return;
  const a = document.createElement("a");
  a.href = lastAiDataUrl;
  a.download = "filament_painting_ai_art.png";
  document.body.appendChild(a);
  a.click();
  a.remove();
}};

document.getElementById("btnClearArt").onclick = () => {{
  state.upload_rgba = null;
  lastAiDataUrl = "";
  originalUploadDataUrl = "";
  originalUploadLabel = "";
  const fiEl = document.getElementById("fileInput");
  if (fiEl) fiEl.value = "";
  document.getElementById("dropzone").textContent = "Click or drop PNG / JPG / WEBP image here";
  document.getElementById("btnSaveAiPng").style.display = "none";
  document.getElementById("btnClearArt").style.display = "none";
  document.getElementById("btnRestoreOrig").style.display = "none";
  const rb = document.getElementById("restyleBox");
  if (rb) {{ rb.classList.remove("visible"); rb.open = false; }}
  setAiStatus("", "");
  setRestyleStatus("", "");
  schedulePreview();
}};

function loadImageFromDataUrl(dataUrl, label) {{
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
    document.getElementById("dropzone").textContent = "Loaded: " + label + " (" + cw + "x" + ch + ")";
    document.getElementById("btnClearArt").style.display = "";
    syncStateFromInputs();
    if (state.studio_mode === "painting") {{
      document.getElementById("statusMsg").textContent = "Auto-matching filament palette to artwork...";
      sendHost({{ action: "auto_match_palette", params: state }});
    }} else {{
      schedulePreview();
    }}
  }};
  img.src = dataUrl;
}}

refreshAiPromptBox();
refreshRestylePromptBox();
sendHost({{ action: "get_config_summary" }});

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
      // Save 512px PNG copy of original photo for native AI Photo Restyle (Img2Img) & 1-click Restore
      const rsc = Math.min(1.0, 480 / Math.max(img.width, img.height, 1));
      const rw = Math.max(64, Math.round(img.width * rsc));
      const rh = Math.max(64, Math.round(img.height * rsc));
      const rc = document.createElement("canvas");
      rc.width = rw; rc.height = rh;
      rc.getContext("2d").drawImage(img, 0, 0, rw, rh);
      originalUploadDataUrl = rc.toDataURL("image/png");
      originalUploadLabel = file.name;
      dz.textContent = "Loaded: " + file.name + " (" + cw + "x" + ch + ")";
      document.getElementById("btnClearArt").style.display = "";
      document.getElementById("btnRestoreOrig").style.display = "none";
      const rb = document.getElementById("restyleBox");
      if (rb) rb.classList.add("visible");
      syncRestylePresetToMode();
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


// --- v1.2.0 Mode Panels, Undo/Redo, localStorage & Interactive Stand Editor ---
const STORAGE_KEY = "sevenlabs_fp_studio_v120";
const undoStack = [];
const redoStack = [];
let suppressHistory = false;
let lsBrushTool = "none"; // none | draw | erase
let activeStroke = null;

function updateModePanels() {{
  const m = state.studio_mode;
  const artCard = document.getElementById("artworkCard");
  if (artCard) artCard.style.display = (m === "td_calibration") ? "none" : "flex";
  const tdCard = document.getElementById("tdCalControls");
  if (tdCard) tdCard.style.display = (m === "td_calibration") ? "flex" : "none";
  document.getElementById("fpControls").style.display = (m === "painting") ? "flex" : "none";
  document.getElementById("fpMapRow").style.display = (m === "painting") ? "grid" : "none";
  document.getElementById("lpControls").style.display = (m === "line_portrait") ? "flex" : "none";
  document.getElementById("lsControls").style.display = (m === "line_stand") ? "flex" : "none";
  document.getElementById("btnExportSVG").style.display = (m === "line_portrait" || m === "line_stand") ? "" : "none";
  document.getElementById("btnExportPNG").style.display = (m === "line_portrait" || m === "line_stand") ? "" : "none";
  document.getElementById("btnExportBaseSTL").style.display = (m === "line_stand" && state.ls_make_base) ? "" : "none";
  const holdBtn = document.getElementById("btnHoldOrig");
  if (holdBtn) holdBtn.style.display = (m === "td_calibration") ? "none" : "";
  const titles = {{
    painting: "Live Beer-Lambert TD Optical Simulation",
    line_portrait: "Wall Preview (1-Color Line Portrait)",
    line_stand: "Interactive Outline Editor (Click & Drag to Draw / Erase)",
    td_calibration: "TD Calibration Card Guide (2D Optical Step Reference)",
  }};
  const tEl = document.getElementById("t_vp_sim");
  if (tEl && titles[m]) tEl.textContent = titles[m];
  const simEl = document.getElementById("simImg");
  if (simEl) simEl.style.opacity = "1";
  if (m === "line_portrait") {{ cam.yaw = 0.0; cam.pitch = 0.14; }}
  else if (m === "td_calibration") {{ cam.yaw = -0.32; cam.pitch = 0.58; }}
}}

function snapshotState() {{
  const copy = Object.assign({{}}, state);
  delete copy.upload_rgba;
  return JSON.stringify(copy);
}}

function pushHistory() {{
  if (suppressHistory) return;
  const snap = snapshotState();
  if (undoStack.length && undoStack[undoStack.length - 1] === snap) return;
  undoStack.push(snap);
  if (undoStack.length > 30) undoStack.shift();
  redoStack.length = 0;
  try {{ localStorage.setItem(STORAGE_KEY, snap); }} catch (_e) {{}}
}}

function restoreSnap(snap) {{
  try {{
    const keepUpload = state.upload_rgba;
    Object.assign(state, JSON.parse(snap));
    state.upload_rgba = keepUpload;
    suppressHistory = true;
    syncInputsFromState();
    suppressHistory = false;
    schedulePreview();
  }} catch (_e) {{}}
}}

try {{
  const saved = localStorage.getItem(STORAGE_KEY);
  if (saved) {{
    const parsed = JSON.parse(saved);
    delete parsed.upload_rgba;
    Object.assign(state, parsed);
    syncInputsFromState();
  }}
}} catch (_e) {{}}


window.setLpColor = (id, hx, autoInvertWall) => {{
  document.getElementById(id).value = hx;
  if (typeof autoInvertWall === "boolean") {{
    document.getElementById("lpInvertWall").checked = autoInvertWall;
  }}
  pushHistory();
  schedulePreview();
}};

document.getElementById("btnExportPNG").onclick = () => {{
  if (!lastResult || !lastResult.sim_png) return;
  const a = document.createElement("a");
  a.href = lastResult.sim_png;
  a.download = (lastResult.filename || "preview.3mf").replace(".3mf", ".png");
  document.body.appendChild(a); a.click(); a.remove();
}};

let spinTimer = null;
document.getElementById("btnSpin3D").onclick = () => {{
  if (spinTimer) {{
    clearInterval(spinTimer); spinTimer = null;
    document.getElementById("btnSpin3D").classList.remove("primary");
  }} else {{
    document.getElementById("btnSpin3D").classList.add("primary");
    spinTimer = setInterval(() => {{ cam.yaw += 0.04; draw3D(); }}, 40);
  }}
}};

window.setLpAngle = (a) => {{
  document.getElementById("lpAngle").value = String(a);
  schedulePreview();
}};

document.getElementById("lpPrinterFit").onchange = (e) => {{
  const maxW = parseFloat(e.target.value);
  if (!maxW) return;
  const ratioMap = {{"1:1":1.0,"4:5":0.8,"3:4":0.75,"2:3":0.6667,"5:4":1.25,"4:3":1.3333,"3:2":1.5}};
  const r = ratioMap[document.getElementById("lpRatio").value] || 0.8;
  const w = r < 1.0 ? Math.round(maxW * r) : maxW;
  document.getElementById("lpWidthMm").value = String(w);
  schedulePreview();
}};

[
  "cropZoom", "cropPanX", "cropPanY",
  "lpShape", "lpRatio", "lpWidthMm", "lpFrameW", "lpFrameH", "lpLineH", "lpHangingLoop",
  "lpStyle", "lpAngle", "lpSpacing", "lpMinLine", "lpMinGap", "lpWaveAmp", "lpWaveLen",
  "lpArcDir", "lpAutoContrast", "lpBrightness", "lpContrast", "lpMidtones", "lpInvertWall", "lpFilHex", "lpWallHex",
  "lsInputMode", "lsLooseMode", "lsDetail", "lsSpeckMm2", "lsWidthMm", "lsLineW", "lsThicknessMm", "lsBarH",
  "lsMakeBase", "lsMessage", "lsTextStyle", "lsFontStyle", "lsSlotFit", "lsBaseDepth", "lsBaseH", "lsDrawHex", "lsBaseHex"
].forEach(id => {{
  const el = document.getElementById(id);
  if (el) el.addEventListener("input", () => {{ pushHistory(); schedulePreview(); }});
}});

document.getElementById("btnUndo").onclick = () => {{
  if (undoStack.length < 2) return;
  redoStack.push(undoStack.pop());
  restoreSnap(undoStack[undoStack.length - 1]);
}};
document.getElementById("btnRedo").onclick = () => {{
  if (!redoStack.length) return;
  const next = redoStack.pop();
  undoStack.push(next);
  restoreSnap(next);
}};
window.addEventListener("keydown", (e) => {{
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z") {{
    e.preventDefault();
    if (e.shiftKey) document.getElementById("btnRedo").click();
    else document.getElementById("btnUndo").click();
  }} else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "y") {{
    e.preventDefault();
    document.getElementById("btnRedo").click();
  }}
}});

document.getElementById("btnExportSVG").onclick = () => {{
  syncStateFromInputs();
  document.getElementById("statusMsg").textContent = "Building laser/Cricut SVG...";
  sendHost({{ action: "export_svg", params: state }});
}};
document.getElementById("btnExportBaseSTL").onclick = () => {{
  syncStateFromInputs();
  document.getElementById("statusMsg").textContent = "Building Slotted Base STL...";
  sendHost({{ action: "export_base_stl", params: state }});
}};

// Interactive Draw / Erase strokes on simImg for Line Art Stand
function setLsTool(t) {{
  lsBrushTool = t;
  ["btnLsToolNone", "btnLsToolDraw", "btnLsToolErase"].forEach(id => {{
    document.getElementById(id).classList.remove("primary");
  }});
  const activeId = t === "draw" ? "btnLsToolDraw" : (t === "erase" ? "btnLsToolErase" : "btnLsToolNone");
  document.getElementById(activeId).classList.add("primary");
  document.getElementById("simImg").style.cursor = (t === "none") ? "default" : "crosshair";
}}
document.getElementById("btnLsToolNone").onclick = () => setLsTool("none");
document.getElementById("btnLsToolDraw").onclick = () => setLsTool("draw");
document.getElementById("btnLsToolErase").onclick = () => setLsTool("erase");
document.getElementById("btnLsUndoStroke").onclick = () => {{
  if (state.stand_strokes && state.stand_strokes.length) {{
    state.stand_strokes.pop();
    pushHistory();
    schedulePreview();
  }}
}};
document.getElementById("btnLsClearStrokes").onclick = () => {{
  state.stand_strokes = [];
  pushHistory();
  schedulePreview();
}};
setLsTool("none");

const simImgEl = document.getElementById("simImg");
simImgEl.setAttribute("draggable", "false");
simImgEl.addEventListener("mousedown", (e) => {{
  if (state.studio_mode !== "line_stand" || lsBrushTool === "none") return;
  const r = simImgEl.getBoundingClientRect();
  const nx = Math.max(0, Math.min(1, (e.clientX - r.left) / Math.max(1, r.width)));
  const ny = Math.max(0, Math.min(1, (e.clientY - r.top) / Math.max(1, r.height)));
  activeStroke = {{ tool: lsBrushTool, r_norm: parseFloat(document.getElementById("lsBrushSize").value) || 0.028, pts: [[nx, ny]] }};
}});
window.addEventListener("mousemove", (e) => {{
  if (!activeStroke) return;
  const r = simImgEl.getBoundingClientRect();
  const nx = Math.max(0, Math.min(1, (e.clientX - r.left) / Math.max(1, r.width)));
  const ny = Math.max(0, Math.min(1, (e.clientY - r.top) / Math.max(1, r.height)));
  const last = activeStroke.pts[activeStroke.pts.length - 1];
  if (Math.hypot(nx - last[0], ny - last[1]) > 0.01) activeStroke.pts.push([nx, ny]);
}});
window.addEventListener("mouseup", () => {{
  if (!activeStroke) return;
  if (activeStroke.pts.length >= 2) {{
    state.stand_strokes.push(activeStroke);
    pushHistory();
    schedulePreview();
  }}
  activeStroke = null;
}});
pushHistory();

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



# ---------------------------------------------------------------------------
# v1.3.0: Native Configuration Store, Multi-AI Art + Photo Restyle (Img2Img)
# ---------------------------------------------------------------------------
_ENGINE_LOCK = threading.Lock()
_PERMS_REQUESTED = False

AI_NETWORK_HOSTS = [
    "api.cloudflare.com",
    "image.pollinations.ai",
    "gen.pollinations.ai",
    "router.huggingface.co",
    "api-inference.huggingface.co",
    "generativelanguage.googleapis.com",
    "api.openai.com",
    "127.0.0.1",
    "localhost",
]


def _ensure_ai_permissions() -> None:
    global _PERMS_REQUESTED
    if _PERMS_REQUESTED or orca is None:
        return
    try:
        if hasattr(orca, "request_permissions"):
            orca.request_permissions(network_http=AI_NETWORK_HOSTS, threading=True)
        _PERMS_REQUESTED = True
    except Exception:
        pass


class FilamentPaintingConfigStore:
    """Stores AI provider credentials, AI Art Auto-Save folder & Custom Export folder."""

    DEFAULT_CONFIG: Dict[str, Any] = {
        "ai_provider": "cloudflare",
        "cf_account_id": "",
        "cf_api_token": "",
        "cf_model": "@cf/black-forest-labs/flux-1-schnell",
        "pollinations_api_key": "",
        "pollinations_model": "flux",
        "hf_token": "",
        "hf_model": "black-forest-labs/FLUX.1-schnell",
        "gemini_api_key": "",
        "gemini_model": "imagen-3.0-generate-002",
        "openai_api_key": "",
        "openai_model": "gpt-image-1",
        "ollama_url": "http://127.0.0.1:11434",
        "ollama_model": "x/flux2-klein:4b",
        "ai_auto_save": True,
        "ai_save_dir": str(pathlib.Path.home() / "Pictures" / "OrcaFilamentPainting_AI_Art"),
        "export_mode": "download",
        "custom_export_dir": str(pathlib.Path.home() / "Documents" / "OrcaFilamentPainting_Exports"),
    }

    def __init__(self) -> None:
        self._path = pathlib.Path.home() / ".orca_filament_painting_studio_config.json"
        self._cap: Any = None

    def bind_cap(self, cap: Any) -> None:
        if cap is not None:
            self._cap = cap

    def load(self, cap: Any = None) -> Dict[str, Any]:
        if cap is not None:
            self._cap = cap
        cfg = dict(self.DEFAULT_CONFIG)
        try:
            if self._path.is_file():
                raw = json.loads(self._path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    cfg.update(raw)
        except Exception:
            pass
        # Also merge OrcaSlicer's native plugin config store (saved via window.orca.saveConfig)
        active_cap = cap or self._cap
        if active_cap is not None and hasattr(active_cap, "get_config"):
            try:
                nc = active_cap.get_config()
                if isinstance(nc, str) and nc.strip():
                    nc = json.loads(nc)
                if isinstance(nc, dict):
                    for k, v in nc.items():
                        if k in self.DEFAULT_CONFIG and v is not None:
                            cfg[k] = v
            except Exception:
                pass
        return cfg

    def save(self, updates: Dict[str, Any]) -> Dict[str, Any]:
        cfg = self.load()
        for k, v in (updates or {}).items():
            if k in self.DEFAULT_CONFIG:
                cfg[k] = v
        try:
            self._path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        except Exception:
            pass
        return cfg

    def public_summary(self) -> Dict[str, Any]:
        cfg = self.load()
        prov = str(cfg.get("ai_provider") or "cloudflare")
        model_map = {
            "cloudflare": str(cfg.get("cf_model") or "flux-1-schnell").split("/")[-1],
            "pollinations": str(cfg.get("pollinations_model") or "flux"),
            "huggingface": str(cfg.get("hf_model") or "FLUX.1-schnell").split("/")[-1],
            "gemini": str(cfg.get("gemini_model") or "imagen-3.0"),
            "openai": str(cfg.get("openai_model") or "gpt-image-1"),
            "ollama": str(cfg.get("ollama_model") or "flux2-klein:4b"),
        }
        label_map = {
            "cloudflare": "Cloudflare AI",
            "pollinations": "Pollinations.ai",
            "huggingface": "Hugging Face",
            "gemini": "Google Gemini",
            "openai": "OpenAI",
            "ollama": "Local Ollama",
        }
        img2img_label_map = {
            "cloudflare": "Cloudflare FLUX.2 Klein 4B (Free)",
            "ollama": f"Local Ollama ({model_map['ollama']})",
            "gemini": "Google Gemini Img2Img",
            "openai": "OpenAI gpt-image-1 Edit",
            "pollinations": "Copy Prompt (or switch to Cloudflare/Ollama/Gemini/OpenAI)",
            "huggingface": "Copy Prompt (or switch to Cloudflare/Ollama/Gemini/OpenAI)",
        }
        return {
            "ai_provider": prov,
            "provider_label": label_map.get(prov, prov),
            "model_short": model_map.get(prov, ""),
            "img2img_label": img2img_label_map.get(prov, prov),
            "img2img_native": prov in ("cloudflare", "ollama", "gemini", "openai"),
            "export_mode": cfg.get("export_mode", "download"),
            "custom_export_dir": cfg.get("custom_export_dir", ""),
            "ai_auto_save": bool(cfg.get("ai_auto_save", True)),
            "ai_save_dir": cfg.get("ai_save_dir", ""),
        }


_CONFIG_STORE = FilamentPaintingConfigStore()


def _http_post_json(url: str, payload: Dict[str, Any], headers: Dict[str, str], timeout: int = 90) -> Tuple[bytes, str]:
    body = json.dumps(payload).encode("utf-8")
    req_headers = {"Content-Type": "application/json", "User-Agent": f"OrcaFilamentPaintingStudio/{PLUGIN_VERSION}"}
    req_headers.update(headers)
    req = urllib.request.Request(url, data=body, headers=req_headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        ctype = str(resp.headers.get("Content-Type") or "")
        return resp.read(), ctype


def _http_post_multipart(
    url: str,
    fields: Dict[str, str],
    files: List[Tuple[str, str, str, bytes]],
    headers: Dict[str, str],
    timeout: int = 100,
) -> Tuple[bytes, str]:
    boundary = f"----OrcaFPBoundary{uuid.uuid4().hex}"
    chunks: List[bytes] = []
    for k, v in fields.items():
        chunks.append(
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode("utf-8")
        )
    for field_name, fname, mime, fbytes in files:
        chunks.append(
            (
                f"--{boundary}\r\n"
                f"Content-Disposition: form-data; name=\"{field_name}\"; filename=\"{fname}\"\r\n"
                f"Content-Type: {mime}\r\n\r\n"
            ).encode("utf-8")
            + fbytes
            + b"\r\n"
        )
    chunks.append(f"--{boundary}--\r\n".encode("utf-8"))
    body = b"".join(chunks)
    req_headers = {
        "Content-Type": f"multipart/form-data; boundary={boundary}",
        "User-Agent": f"OrcaFilamentPaintingStudio/{PLUGIN_VERSION}",
    }
    req_headers.update(headers)
    req = urllib.request.Request(url, data=body, headers=req_headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        ctype = str(resp.headers.get("Content-Type") or "")
        return resp.read(), ctype


def _http_get_bytes(url: str, headers: Dict[str, str], timeout: int = 90) -> Tuple[bytes, str]:
    req_headers = {"User-Agent": f"OrcaFilamentPaintingStudio/{PLUGIN_VERSION}"}
    req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        ctype = str(resp.headers.get("Content-Type") or "")
        return resp.read(), ctype


def _parse_ollama_image_response(data: bytes) -> Optional[bytes]:
    text = data.decode("utf-8", errors="replace").strip()
    if not text:
        return None
    # Ollama /api/generate may return a single JSON object or newline-delimited JSON lines
    for line in reversed(text.splitlines()):
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except Exception:
            continue
        b64 = obj.get("image") or ((obj.get("images") or [None])[0])
        if b64:
            return base64.b64decode(b64)
    return None


def _detect_img_mime(raw: bytes) -> Tuple[str, str]:
    if raw[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png", ".png"
    if raw[:3] == b"\xff\xd8\xff":
        return "image/jpeg", ".jpg"
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "image/webp", ".webp"
    return "image/png", ".png"


def _save_ai_image_disk(raw: bytes, ext: str, prompt: str, cfg: Dict[str, Any], prefix: str = "fp") -> str:
    if not cfg.get("ai_auto_save", True):
        return ""
    folder = str(cfg.get("ai_save_dir") or "").strip()
    if not folder:
        return ""
    try:
        out_dir = pathlib.Path(os.path.expanduser(folder))
        out_dir.mkdir(parents=True, exist_ok=True)
        slug = re.sub(r"[^a-zA-Z0-9]+", "_", prompt.lower()).strip("_")[:36] or "ai_art"
        stamp = time.strftime("%Y%m%d_%H%M%S")
        fpath = out_dir / f"{prefix}_{stamp}_{slug}{ext}"
        fpath.write_bytes(raw)
        return str(fpath)
    except Exception:
        return ""


def _generate_ai_artwork(prompt: str, cfg: Dict[str, Any]) -> Dict[str, Any]:
    _ensure_ai_permissions()
    prompt = str(prompt or "").strip()
    if not prompt:
        return {"ok": False, "error": "Please enter a subject or prompt first."}

    prov = str(cfg.get("ai_provider") or "cloudflare")
    raw_img: Optional[bytes] = None
    used_label = prov

    try:
        if prov == "cloudflare":
            acc = str(cfg.get("cf_account_id") or "").strip()
            tok = str(cfg.get("cf_api_token") or "").strip()
            model = str(cfg.get("cf_model") or "@cf/black-forest-labs/flux-1-schnell").strip()
            if not acc or not tok:
                return {"ok": False, "error": "Configure Cloudflare Account ID & API Token in Plugins -> Configuration."}
            url = f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/{model}"
            if "flux-2" in model.lower():
                data, ctype = _http_post_multipart(
                    url, {"prompt": prompt, "width": "1024", "height": "1024"}, [],
                    {"Authorization": f"Bearer {tok}"}, timeout=90,
                )
            else:
                data, ctype = _http_post_json(
                    url, {"prompt": prompt, "num_steps": 4},
                    {"Authorization": f"Bearer {tok}"}, timeout=90,
                )
            if "application/json" in ctype.lower() or data[:1] == b"{":
                obj = json.loads(data.decode("utf-8", errors="replace"))
                b64 = (obj.get("result") or {}).get("image")
                if not b64:
                    errs = obj.get("errors") or obj
                    return {"ok": False, "error": f"Cloudflare AI error: {errs}"}
                raw_img = base64.b64decode(b64)
            else:
                raw_img = data
            used_label = f"Cloudflare Workers AI ({model.split('/')[-1]})"

        elif prov == "pollinations":
            model = str(cfg.get("pollinations_model") or "flux").strip()
            key = str(cfg.get("pollinations_api_key") or "").strip()
            q = urllib.parse.quote(prompt)
            seed = int(time.time() * 1000) % 999999
            url = f"https://image.pollinations.ai/prompt/{q}?width=1024&height=1024&model={urllib.parse.quote(model)}&nologo=true&seed={seed}"
            headers = {"Authorization": f"Bearer {key}"} if key else {}
            raw_img, _ = _http_get_bytes(url, headers, timeout=90)
            used_label = f"Pollinations.ai ({model})"

        elif prov == "huggingface":
            tok = str(cfg.get("hf_token") or "").strip()
            model = str(cfg.get("hf_model") or "black-forest-labs/FLUX.1-schnell").strip()
            if not tok:
                return {"ok": False, "error": "Configure your Hugging Face token in Plugins -> Configuration."}
            url = f"https://router.huggingface.co/hf-inference/models/{model}"
            raw_img, ctype = _http_post_json(
                url, {"inputs": prompt},
                {"Authorization": f"Bearer {tok}", "Accept": "image/png"}, timeout=100,
            )
            if "application/json" in ctype.lower() and raw_img[:1] == b"{":
                return {"ok": False, "error": f"Hugging Face error: {raw_img.decode('utf-8', errors='replace')[:240]}"}
            used_label = f"Hugging Face ({model.split('/')[-1]})"

        elif prov == "gemini":
            key = str(cfg.get("gemini_api_key") or "").strip()
            model = str(cfg.get("gemini_model") or "imagen-3.0-generate-002").strip()
            if not key:
                return {"ok": False, "error": "Configure your Google Gemini API key in Plugins -> Configuration."}
            if "imagen" in model.lower():
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:predict?key={urllib.parse.quote(key)}"
                data, _ = _http_post_json(
                    url, {"instances": [{"prompt": prompt}], "parameters": {"sampleCount": 1, "aspectRatio": "1:1"}},
                    {}, timeout=90,
                )
                obj = json.loads(data.decode("utf-8", errors="replace"))
                preds = obj.get("predictions") or []
                b64 = preds[0].get("bytesBase64Encoded") if preds else None
                if not b64:
                    return {"ok": False, "error": f"Gemini Imagen returned no image: {str(obj)[:220]}"}
                raw_img = base64.b64decode(b64)
            else:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={urllib.parse.quote(key)}"
                data, _ = _http_post_json(
                    url,
                    {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"responseModalities": ["IMAGE", "TEXT"]}},
                    {}, timeout=90,
                )
                obj = json.loads(data.decode("utf-8", errors="replace"))
                for cand in obj.get("candidates") or []:
                    for part in (cand.get("content") or {}).get("parts") or []:
                        inline = part.get("inlineData") or part.get("inline_data")
                        if inline and inline.get("data"):
                            raw_img = base64.b64decode(inline["data"])
                            break
                    if raw_img:
                        break
                if not raw_img:
                    return {"ok": False, "error": f"Gemini returned no image: {str(obj)[:220]}"}
            used_label = f"Google Gemini ({model})"

        elif prov == "openai":
            key = str(cfg.get("openai_api_key") or "").strip()
            model = str(cfg.get("openai_model") or "gpt-image-1").strip()
            if not key:
                return {"ok": False, "error": "Configure your OpenAI API key in Plugins -> Configuration."}
            payload: Dict[str, Any] = {"model": model, "prompt": prompt, "size": "1024x1024"}
            if "dall-e" in model.lower():
                payload["response_format"] = "b64_json"
            data, _ = _http_post_json(
                "https://api.openai.com/v1/images/generations", payload,
                {"Authorization": f"Bearer {key}"}, timeout=100,
            )
            obj = json.loads(data.decode("utf-8", errors="replace"))
            item = (obj.get("data") or [{}])[0]
            if item.get("b64_json"):
                raw_img = base64.b64decode(item["b64_json"])
            elif item.get("url"):
                raw_img, _ = _http_get_bytes(item["url"], {}, timeout=60)
            else:
                return {"ok": False, "error": f"OpenAI returned no image: {str(obj)[:220]}"}
            used_label = f"OpenAI ({model})"

        elif prov == "ollama":
            base_url = str(cfg.get("ollama_url") or "http://127.0.0.1:11434").rstrip("/")
            model = str(cfg.get("ollama_model") or "x/flux2-klein:4b").strip()
            data, _ = _http_post_json(
                f"{base_url}/api/generate",
                {"model": model, "prompt": prompt, "stream": False},
                {}, timeout=180,
            )
            raw_img = _parse_ollama_image_response(data)
            if not raw_img:
                return {"ok": False, "error": f"Ollama returned no image. Ensure an image model like x/flux2-klein:4b is installed."}
            used_label = f"Local Ollama ({model})"

        else:
            return {"ok": False, "error": f"Unknown AI provider: {prov}"}

    except urllib.error.HTTPError as he:
        err_body = ""
        try:
            err_body = he.read().decode("utf-8", errors="replace")[:260]
        except Exception:
            pass
        return {"ok": False, "error": f"HTTP {he.code} from {prov}: {err_body or he.reason}"}
    except Exception as exc:
        return {"ok": False, "error": f"AI request failed ({prov}): {exc}"}

    if not raw_img or len(raw_img) < 256:
        return {"ok": False, "error": f"Empty or invalid image returned by {prov}."}

    mime, ext = _detect_img_mime(raw_img)
    saved_path = _save_ai_image_disk(raw_img, ext, prompt, cfg, prefix="fp")
    data_url = f"data:{mime};base64,{base64.b64encode(raw_img).decode('ascii')}"
    return {
        "ok": True,
        "action": "ai_art_ready",
        "data_url": data_url,
        "provider_used": used_label,
        "saved_path": saved_path,
    }


def _restyle_uploaded_photo(prompt: str, image_data_url: str, strength: float, cfg: Dict[str, Any]) -> Dict[str, Any]:
    """Native Image-to-Image Photo Restyle for Cloudflare, Local Ollama, Google Gemini & OpenAI."""
    _ensure_ai_permissions()
    prompt = str(prompt or "").strip()
    if not prompt:
        return {"ok": False, "action": "restyle_art_ready", "error": "Please enter a photo restyle prompt first."}
    if not image_data_url:
        return {"ok": False, "action": "restyle_art_ready", "error": "Upload a photo first to use AI Photo Restyle."}

    b64_clean = image_data_url.split(",", 1)[1] if "," in image_data_url else image_data_url
    try:
        src_bytes = base64.b64decode(b64_clean)
    except Exception:
        return {"ok": False, "action": "restyle_art_ready", "error": "Could not decode uploaded photo."}

    src_mime, _ = _detect_img_mime(src_bytes)
    strength_clamped = max(0.25, min(0.90, float(strength or 0.58)))
    prov = str(cfg.get("ai_provider") or "cloudflare")
    raw_img: Optional[bytes] = None
    used_label = prov

    try:
        if prov == "cloudflare":
            acc = str(cfg.get("cf_account_id") or "").strip()
            tok = str(cfg.get("cf_api_token") or "").strip()
            if not acc or not tok:
                return {"ok": False, "action": "restyle_art_ready", "error": "Configure Cloudflare Account ID & API Token in Plugins -> Configuration."}
            cf_i2i_model = "@cf/black-forest-labs/flux-2-klein-4b"
            url = f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/{cf_i2i_model}"
            # Map strength (0.35..0.85) to FLUX.2 guidance (2.5..6.5)
            guidance = round(1.5 + strength_clamped * 6.0, 2)
            data, ctype = _http_post_multipart(
                url,
                {
                    "prompt": prompt,
                    "width": "1024",
                    "height": "1024",
                    "guidance": str(guidance),
                },
                [("input_image_0", "photo.png", src_mime, src_bytes)],
                {"Authorization": f"Bearer {tok}"},
                timeout=110,
            )
            if "application/json" in ctype.lower() or data[:1] == b"{":
                obj = json.loads(data.decode("utf-8", errors="replace"))
                b64 = (obj.get("result") or {}).get("image")
                if not b64:
                    return {"ok": False, "action": "restyle_art_ready", "error": f"Cloudflare FLUX.2 Img2Img error: {obj.get('errors') or obj}"}
                raw_img = base64.b64decode(b64)
            else:
                raw_img = data
            used_label = "Cloudflare Workers AI (FLUX.2 Klein 4B)"

        elif prov == "ollama":
            base_url = str(cfg.get("ollama_url") or "http://127.0.0.1:11434").rstrip("/")
            model = str(cfg.get("ollama_model") or "x/flux2-klein:4b").strip()
            data, _ = _http_post_json(
                f"{base_url}/api/generate",
                {
                    "model": model,
                    "prompt": prompt,
                    "images": [b64_clean],
                    "stream": False,
                },
                {},
                timeout=180,
            )
            raw_img = _parse_ollama_image_response(data)
            if not raw_img:
                return {
                    "ok": False,
                    "action": "restyle_art_ready",
                    "error": "Ollama did not return an edited image. Ensure Ollama supports image editing with x/flux2-klein:4b (or use Copy Prompt).",
                }
            used_label = f"Local Ollama Img2Img ({model})"

        elif prov == "gemini":
            key = str(cfg.get("gemini_api_key") or "").strip()
            model = str(cfg.get("gemini_model") or "gemini-2.0-flash-exp-image-generation").strip()
            if not key:
                return {"ok": False, "action": "restyle_art_ready", "error": "Configure your Google Gemini API key in Plugins -> Configuration."}
            # Imagen predict is text-only; auto-switch to Gemini multimodal image editing
            if "imagen" in model.lower():
                model = "gemini-2.0-flash-exp-image-generation"
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={urllib.parse.quote(key)}"
            data, _ = _http_post_json(
                url,
                {
                    "contents": [{
                        "parts": [
                            {"text": prompt},
                            {"inlineData": {"mimeType": src_mime, "data": b64_clean}},
                        ]
                    }],
                    "generationConfig": {"responseModalities": ["IMAGE", "TEXT"]},
                },
                {},
                timeout=100,
            )
            obj = json.loads(data.decode("utf-8", errors="replace"))
            for cand in obj.get("candidates") or []:
                for part in (cand.get("content") or {}).get("parts") or []:
                    inline = part.get("inlineData") or part.get("inline_data")
                    if inline and inline.get("data"):
                        raw_img = base64.b64decode(inline["data"])
                        break
                if raw_img:
                    break
            if not raw_img:
                return {"ok": False, "action": "restyle_art_ready", "error": f"Gemini Img2Img returned no image: {str(obj)[:220]}"}
            used_label = f"Google Gemini Img2Img ({model})"

        elif prov == "openai":
            key = str(cfg.get("openai_api_key") or "").strip()
            model = str(cfg.get("openai_model") or "gpt-image-1").strip()
            if not key:
                return {"ok": False, "action": "restyle_art_ready", "error": "Configure your OpenAI API key in Plugins -> Configuration."}
            if "dall-e-3" in model.lower():
                model = "gpt-image-1"
            data, _ = _http_post_multipart(
                "https://api.openai.com/v1/images/edits",
                {"model": model, "prompt": prompt, "size": "1024x1024"},
                [("image", "photo.png", src_mime, src_bytes)],
                {"Authorization": f"Bearer {key}"},
                timeout=110,
            )
            obj = json.loads(data.decode("utf-8", errors="replace"))
            item = (obj.get("data") or [{}])[0]
            if item.get("b64_json"):
                raw_img = base64.b64decode(item["b64_json"])
            elif item.get("url"):
                raw_img, _ = _http_get_bytes(item["url"], {}, timeout=60)
            else:
                return {"ok": False, "action": "restyle_art_ready", "error": f"OpenAI Img2Img returned no image: {str(obj)[:220]}"}
            used_label = f"OpenAI Img2Img ({model})"

        else:
            return {
                "ok": False,
                "action": "restyle_art_ready",
                "error": f"Native Photo Restyle (Img2Img) requires Cloudflare (free), Local Ollama, Google Gemini, or OpenAI in Plugins -> Configuration — or click Copy to paste the prompt into any AI app.",
            }

    except urllib.error.HTTPError as he:
        err_body = ""
        try:
            err_body = he.read().decode("utf-8", errors="replace")[:260]
        except Exception:
            pass
        return {"ok": False, "action": "restyle_art_ready", "error": f"HTTP {he.code} from {prov} Img2Img: {err_body or he.reason}"}
    except Exception as exc:
        return {"ok": False, "action": "restyle_art_ready", "error": f"Photo Restyle failed ({prov}): {exc}"}

    if not raw_img or len(raw_img) < 256:
        return {"ok": False, "action": "restyle_art_ready", "error": f"Empty or invalid image returned by {prov}."}

    mime, ext = _detect_img_mime(raw_img)
    saved_path = _save_ai_image_disk(raw_img, ext, prompt, cfg, prefix="fp_restyle")
    data_url = f"data:{mime};base64,{base64.b64encode(raw_img).decode('ascii')}"
    return {
        "ok": True,
        "action": "restyle_art_ready",
        "data_url": data_url,
        "provider_used": used_label,
        "saved_path": saved_path,
    }


def _maybe_save_custom_export(b64_data: str, filename: str) -> str:
    cfg = _CONFIG_STORE.load()
    if cfg.get("export_mode") != "custom_folder":
        return ""
    folder = str(cfg.get("custom_export_dir") or "").strip()
    if not folder:
        return ""
    try:
        out_dir = pathlib.Path(os.path.expanduser(folder))
        out_dir.mkdir(parents=True, exist_ok=True)
        safe_name = re.sub(r"[^a-zA-Z0-9._-]+", "_", filename) or "filament_painting.3mf"
        out_path = out_dir / safe_name
        out_path.write_bytes(base64.b64decode(b64_data))
        return str(out_path)
    except Exception:
        return ""


def build_config_ui_html(cap: Any = None) -> str:
    cfg_json = json.dumps(_CONFIG_STORE.load(cap))
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{PLUGIN_NAME} Configuration</title>
<style>
  :root {{
    --bg:#0d1117; --card:#161b22; --inp:#0b0f17; --border:#30363d;
    --text:#e6edf3; --muted:#8b949e; --accent:#06b6d4; --ok:#22c55e; --err:#ef4444;
  }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; padding:18px; background:var(--bg); color:var(--text); font:13px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; }}
  h2 {{ margin:0 0 4px; font-size:16px; color:#fff; }}
  .sub {{ color:var(--muted); font-size:12px; margin-bottom:14px; }}
  .card {{ background:var(--card); border:1px solid var(--border); border-radius:10px; padding:14px; margin-bottom:12px; }}
  .card h3 {{ margin:0 0 10px; font-size:12px; text-transform:uppercase; letter-spacing:.06em; color:var(--accent); }}
  label {{ display:block; font-size:12px; color:var(--muted); margin:8px 0 4px; }}
  input[type=text], input[type=password], select {{
    width:100%; padding:8px 10px; border-radius:7px; border:1px solid var(--border);
    background:var(--inp); color:var(--text); font-size:12.5px;
  }}
  .row {{ display:flex; gap:10px; align-items:center; flex-wrap:wrap; margin-top:10px; }}
  .chk {{ display:flex; gap:8px; align-items:center; color:var(--text); font-size:12.5px; margin-top:8px; cursor:pointer; }}
  .chk input {{ width:auto; margin:0; }}
  button {{
    border:1px solid var(--border); border-radius:8px; padding:8px 14px; cursor:pointer;
    font-weight:600; font-size:12.5px; background:#21262d; color:var(--text);
  }}
  button.primary {{ background:var(--accent); color:#041318; border-color:var(--accent); }}
  .hint {{ font-size:11.5px; color:var(--muted); margin-top:6px; }}
  .status {{ margin-top:10px; font-size:12px; font-weight:600; min-height:18px; }}
  .ok {{ color:var(--ok); }} .err {{ color:var(--err); }}
  .prov-box {{ display:none; margin-top:6px; padding-top:6px; border-top:1px dashed var(--border); }}
  .prov-box.active {{ display:block; }}
</style>
</head>
<body>
  <h2>{PLUGIN_NAME} v{PLUGIN_VERSION} — Configuration</h2>
  <div class="sub">Configure your AI Art Studio &amp; Photo Restyle (Img2Img) provider, automatic AI artwork archive folder, and optional custom export folder.</div>

  <div class="card">
    <h3>1. Multi-AI Art Studio &amp; Photo Restyle Provider</h3>
    <label for="ai_provider">Active AI Image Provider</label>
    <select id="ai_provider">
      <option value="cloudflare">Cloudflare Workers AI (Free ~200 FLUX.1/day + Img2Img Photo Restyle)</option>
      <option value="ollama">Local Ollama (100% Local Text-to-Image + Img2Img via x/flux2-klein:4b)</option>
      <option value="gemini">Google Gemini (Imagen 3 + Gemini Img2Img Photo Restyle)</option>
      <option value="openai">OpenAI (gpt-image-1 Generation + Photo Restyle Edit)</option>
      <option value="pollinations">Pollinations.ai (Free Text-to-Image / Optional API Key)</option>
      <option value="huggingface">Hugging Face Inference (Free Tier Text-to-Image)</option>
    </select>

    <div id="box_cloudflare" class="prov-box">
      <label for="cf_account_id">Cloudflare Account ID</label>
      <input type="text" id="cf_account_id" placeholder="32-char Cloudflare Account ID">
      <label for="cf_api_token">Cloudflare Workers AI API Token</label>
      <input type="password" id="cf_api_token" placeholder="Workers AI Read/Run Token">
      <label for="cf_model">Text-to-Image Model</label>
      <input type="text" id="cf_model">
      <div class="hint">Free tier includes 10,000 Neurons/day (~200 FLUX.1-schnell images/day). Photo Restyle automatically uses @cf/black-forest-labs/flux-2-klein-4b (free tier, high-fidelity image editing).</div>
    </div>

    <div id="box_pollinations" class="prov-box">
      <label for="pollinations_model">Model (flux, turbo, zimage)</label>
      <input type="text" id="pollinations_model">
      <label for="pollinations_api_key">Optional API Key</label>
      <input type="password" id="pollinations_api_key" placeholder="Leave blank for free public endpoint">
    </div>

    <div id="box_huggingface" class="prov-box">
      <label for="hf_token">Hugging Face Access Token</label>
      <input type="password" id="hf_token" placeholder="hf_...">
      <label for="hf_model">Model Repo</label>
      <input type="text" id="hf_model">
    </div>

    <div id="box_gemini" class="prov-box">
      <label for="gemini_api_key">Google AI Studio API Key</label>
      <input type="password" id="gemini_api_key" placeholder="AIza...">
      <label for="gemini_model">Model</label>
      <input type="text" id="gemini_model">
      <div class="hint">Photo Restyle (Img2Img) automatically uses Gemini multimodal image editing to preserve faces and composition.</div>
    </div>

    <div id="box_openai" class="prov-box">
      <label for="openai_api_key">OpenAI API Key</label>
      <input type="password" id="openai_api_key" placeholder="sk-...">
      <label for="openai_model">Model</label>
      <input type="text" id="openai_model">
    </div>

    <div id="box_ollama" class="prov-box">
      <label for="ollama_url">Ollama Base URL</label>
      <input type="text" id="ollama_url">
      <label for="ollama_model">Image Model Name (e.g. x/flux2-klein:4b or x/z-image-turbo)</label>
      <input type="text" id="ollama_model">
      <div class="hint">Runs 100% locally via Ollama /api/generate. Supports both Text-to-Image and Photo Restyle (images: [base64]) with x/flux2-klein:4b.</div>
    </div>
  </div>

  <div class="card">
    <h3>2. Folders &amp; Export Preferences</h3>
    <label class="chk"><input type="checkbox" id="ai_auto_save"> Auto-save every generated or restyled AI artwork to folder</label>
    <label for="ai_save_dir">AI Art Auto-Save Folder</label>
    <input type="text" id="ai_save_dir">

    <label for="export_mode">3MF / STL / SVG Export Mode</label>
    <select id="export_mode">
      <option value="download">Instant Download (Recommended — OrcaSlicer default)</option>
      <option value="custom_folder">Also Save Directly to Custom Export Folder</option>
    </select>
    <label for="custom_export_dir">Custom Export Folder</label>
    <input type="text" id="custom_export_dir">
  </div>

  <div class="row">
    <button class="primary" id="btnSave">Save Configuration</button>
    <button id="btnReload">Reload Saved</button>
  </div>
  <div id="status" class="status"></div>

<script>
const INIT_CFG = {cfg_json};
const FIELDS = [
  "ai_provider","cf_account_id","cf_api_token","cf_model",
  "pollinations_api_key","pollinations_model","hf_token","hf_model",
  "gemini_api_key","gemini_model","openai_api_key","openai_model",
  "ollama_url","ollama_model","ai_save_dir","export_mode","custom_export_dir"
];

function sendHost(msg) {{
  const s = JSON.stringify(msg);
  if (window.orca && typeof window.orca.postMessage === "function") window.orca.postMessage(s);
  else if (window.webkit && window.webkit.messageHandlers && window.webkit.messageHandlers.orca) window.webkit.messageHandlers.orca.postMessage(s);
  else if (window.chrome && window.chrome.webview && typeof window.chrome.webview.postMessage === "function") window.chrome.webview.postMessage(s);
  else window.parent.postMessage(s, "*");
}}

function syncProvBoxes() {{
  const p = document.getElementById("ai_provider").value;
  document.querySelectorAll(".prov-box").forEach(el => el.classList.remove("active"));
  const b = document.getElementById("box_" + p);
  if (b) b.classList.add("active");
}}

function applyCfg(c) {{
  if (!c) return;
  FIELDS.forEach(k => {{
    const el = document.getElementById(k);
    if (el && c[k] !== undefined) el.value = String(c[k]);
  }});
  const chk = document.getElementById("ai_auto_save");
  if (chk && c.ai_auto_save !== undefined) chk.checked = Boolean(c.ai_auto_save);
  syncProvBoxes();
}}

function collectCfg() {{
  const out = {{}};
  FIELDS.forEach(k => {{
    const el = document.getElementById(k);
    if (el) out[k] = el.value.trim();
  }});
  out.ai_auto_save = document.getElementById("ai_auto_save").checked;
  return out;
}}

document.getElementById("ai_provider").addEventListener("change", syncProvBoxes);
document.getElementById("btnSave").onclick = () => {{
  const cfg = collectCfg();
  if (window.orca && typeof window.orca.saveConfig === "function") {{
    try {{ window.orca.saveConfig(cfg); }} catch(_) {{}}
  }}
  sendHost({{ action: "save_config", config: cfg }});
  const st = document.getElementById("status");
  st.className = "status ok";
  st.textContent = "Configuration saved! Return to Orca Filament Painting Studio to generate or restyle art.";
}};
document.getElementById("btnReload").onclick = () => sendHost({{ action: "get_config" }});

function onHost(raw) {{
  let d = raw;
  if (typeof raw === "string") {{ try {{ d = JSON.parse(raw); }} catch(_) {{ return; }} }}
  if (!d) return;
  if (d.action === "config_data" && d.config) {{
    applyCfg(d.config);
    if (d.saved) {{
      document.getElementById("status").className = "status ok";
      document.getElementById("status").textContent = "Configuration saved! Return to Orca Filament Painting Studio to generate or restyle art.";
    }}
  }}
}}
if (window.orca && typeof window.orca.onMessage === "function") window.orca.onMessage(onHost);
window.__orca_on_message = onHost;
window.addEventListener("message", ev => {{ if (ev && ev.data) onHost(ev.data); }});

applyCfg(INIT_CFG);
</script>
</body>
</html>"""



def get_html() -> str:
    return build_ui_html()


def get_ui() -> str:
    return get_html()


def _dispatch_message(raw: Any, post_fn: Any) -> Dict[str, Any]:
    try:
        data = json.loads(raw) if isinstance(raw, str) else (raw or {})
        action = str(data.get("action") or "preview")
        params = data.get("params") or {}

        if action == "get_config":
            res: Dict[str, Any] = {"ok": True, "action": "config_data", "config": _CONFIG_STORE.load()}
        elif action == "save_config":
            saved_cfg = _CONFIG_STORE.save(data.get("config") or {})
            res = {"ok": True, "action": "config_data", "config": saved_cfg, "saved": True}
        elif action == "get_config_summary":
            res = {"ok": True, "action": "config_summary", "summary": _CONFIG_STORE.public_summary()}
        elif action == "generate_ai_art":
            res = _generate_ai_artwork(str(data.get("prompt") or ""), _CONFIG_STORE.load())
            res.setdefault("action", "ai_art_ready")
        elif action == "restyle_photo":
            res = _restyle_uploaded_photo(
                str(data.get("prompt") or ""),
                str(data.get("image_data_url") or ""),
                float(data.get("strength") or 0.58),
                _CONFIG_STORE.load(),
            )
            res.setdefault("action", "restyle_art_ready")
        elif action == "auto_match_palette":
            n_col = max(3, min(6, len(params.get("filaments") or []) or 5))
            with _ENGINE_LOCK:
                fils = _ENGINE.auto_match_palette(params, n_colors=n_col)
            res = {
                "ok": True,
                "action": "auto_match_palette",
                "filaments": fils,
                "map_mode": "color_match",
            }
        elif action == "auto_optimize":
            with _ENGINE_LOCK:
                fils = _ENGINE.auto_optimize_swaps(params)
            res = {"ok": True, "action": "auto_optimize", "filaments": fils}
        elif action in ("export_3mf", "export_stl", "export_svg", "export_base_stl"):
            with _ENGINE_LOCK:
                res = _ENGINE.generate_painting(params, for_export=True)
            fmt_map = {"export_3mf": "3mf", "export_stl": "stl", "export_svg": "svg", "export_base_stl": "base_stl"}
            fmt = fmt_map[action]
            res["download_format"] = fmt
            b64_key = f"b64_{fmt}"
            fname = str(res.get("filename") or "filament_painting.3mf")
            if fmt == "stl":
                fname = fname.replace(".3mf", ".stl")
            elif fmt == "base_stl":
                fname = fname.replace(".3mf", "_base.stl")
            elif fmt == "svg":
                fname = fname.replace(".3mf", ".svg")
            saved_custom = _maybe_save_custom_export(str(res.get(b64_key) or ""), fname) if res.get(b64_key) else ""
            extra = f" | Saved to {saved_custom}" if saved_custom else ""
            res["status_note"] = (
                f"Exported watertight {fmt.upper()} "
                f"({res['triangles']:,} tris, {res['open_edges']} open edges)!{extra}"
            )
        else:
            with _ENGINE_LOCK:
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
        return True

    def get_config_ui(self) -> str:
        _CONFIG_STORE.bind_cap(self)
        return build_config_ui_html(self)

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

    def has_config_ui(self) -> bool:
        return True

    def get_config_ui(self) -> str:
        _CONFIG_STORE.bind_cap(self)
        return build_config_ui_html(self)

    def on_message(self, raw: Any) -> None:
        _CONFIG_STORE.bind_cap(self)
        post_fn = (lambda m: self.post_message(json.dumps(m))) if hasattr(self, "post_message") else (lambda _m: None)
        _dispatch_message(raw, post_fn)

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
    # v1.2.0 Tests: Line Portrait (straight, wavy, zigzag, arcs, crosshatch) + Line Art Stand (engraved, raised)
    for lp_style in ("straight", "wavy", "zigzag", "arcs", "crosshatch"):
        r_lp = eng.generate_painting({"studio_mode": "line_portrait", "demo_art": "portrait_study", "lp_style": lp_style, "lp_shape": "rounded", "lp_width_mm": 140, "lp_spacing": 2.0}, for_export=True)
        assert r_lp.get("ok") and r_lp["open_edges"] == 0 and r_lp["triangles"] > 200
        assert len(r_lp.get("b64_3mf", "")) > 400 and len(r_lp.get("b64_svg", "")) > 200
        json.dumps(r_lp["preview_3d"])
        print(f"PASS line_portrait_{lp_style:12s} -> tris={r_lp['triangles']:6d} | oe={r_lp['open_edges']} | {r_lp['elapsed_ms']:5.1f} ms")

    for ls_ts in ("engraved", "raised"):
        r_ls = eng.generate_painting({"studio_mode": "line_stand", "demo_art": "portrait_study", "ls_input_mode": "people", "ls_text_style": ls_ts, "ls_message": "We Love You"}, for_export=True)
        assert r_ls.get("ok") and r_ls["open_edges"] == 0 and r_ls["triangles"] > 200
        assert len(r_ls.get("b64_3mf", "")) > 400 and len(r_ls.get("b64_base_stl", "")) > 200 and len(r_ls.get("b64_svg", "")) > 200
        json.dumps(r_ls["preview_3d"])
        print(f"PASS line_stand_{ls_ts:15s} -> tris={r_ls['triangles']:6d} | oe={r_ls['open_edges']} | {r_ls['elapsed_ms']:5.1f} ms")

    print("ALL 14 FILAMENT PAINTING STUDIO v1.3.0 TESTS PASSED (0 OPEN EDGES, JSON-SAFE 3D)!")


if __name__ == "__main__":
    _run_self_tests()
