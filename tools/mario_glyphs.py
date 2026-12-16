"""Arabic glyphs in the style of the decorative telop font (hsfont_mario + hsfont_mario_out).

Original style (measured on Latin glyphs, work/mariostyle.py):
  colour font cell 206x235, baseline 189: fill = vertical gradient by absolute cell row (yellow -> orange),
  purple outline 14 px around the fill; outline font (mario_out) cell 216x244 baseline 194 = black mask of the colour
  glyph's alpha dilated by ~6 px, its origin 6 px left of the colour glyph's.
Arabic letters join, so the colour glyph is CLIPPED at its joining edges (initial/medial: left edge, final/medial:
right edge) - otherwise each glyph's purple outline would paint a seam over its neighbour.

render_set(font_path, wght, px) -> {cp: Glyph(rgba [H,W,4] uint8 in colour-cell rows, mask_out [H,W] uint8, left,
advance)} where row 0 = cell row 0 (baseline at BASE).
"""
import os
import re
import sys
import unicodedata

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

sys.path.insert(0, os.path.dirname(__file__))
from glyph_render import Renderer, glyph_set  # noqa: E402

BASE = 189           # colour font baseline row
CELL_H = 235
PURPLE = np.array([62, 18, 101], np.float32)
TOP_C = np.array([253, 207, 22], np.float32)
BOT_C = np.array([255, 138, 78], np.float32)
G_TOP, G_BOT = 79, 175   # gradient rows (absolute, colour cell)
STROKE = 14.0
OUTER = 6.0


def form_of(cp):
    m = re.match(r"<(isolated|final|initial|medial)>", unicodedata.decomposition(chr(cp)))
    return m.group(1) if m else "isolated"


def gradient(h):
    y = np.arange(h, dtype=np.float32)
    t = np.clip((y - G_TOP) / (G_BOT - G_TOP), 0, 1)[:, None]
    return TOP_C[None] * (1 - t) + BOT_C[None] * t


def stylize(cov, ox, by, adv, form):
    """cov: coverage [h,w] (0..1) with pen origin at column ox and baseline at row by.
    -> (rgba [H, W], out mask [H, W], left offset relative to the pen, baseline row in the returned images)"""
    pad = int(STROKE + OUTER + 4)
    h, w = cov.shape
    canvas = np.zeros((h + 2 * pad, w + 2 * pad), np.float32)
    canvas[pad:pad + h, pad:pad + w] = cov
    base_row = pad + by
    fill = canvas
    # outline: distance from the fill
    d = ndimage.distance_transform_edt(fill < 0.5)
    alpha = np.clip(STROKE + 0.5 - d, 0, 1)
    alpha = np.maximum(alpha, fill)
    outer = np.clip(STROKE + OUTER + 0.5 - d, 0, 1)
    outer = np.maximum(outer, fill)
    # pen origin column in canvas = pad + ox ; right edge = origin + adv
    x_org = pad + ox
    if form in ("initial", "medial"):   # joins the next letter, which is drawn to the LEFT
        alpha[:, :x_org] = 0
        fill[:, :x_org] = 0
    if form in ("final", "medial"):     # joins the previous letter, drawn to the RIGHT
        alpha[:, x_org + adv:] = 0
        fill[:, x_org + adv:] = 0
    # gradient by absolute colour-cell row: canvas row r <-> cell row r - base_row + BASE
    yy = np.arange(canvas.shape[0], dtype=np.float32) - base_row + BASE
    t = np.clip((yy - G_TOP) / (G_BOT - G_TOP), 0, 1)[:, None]
    g = TOP_C[None] * (1 - t) + BOT_C[None] * t
    rgb = np.broadcast_to(g[:, None, :], canvas.shape + (3,)).copy()
    f = fill[..., None]
    rgb = rgb * f + PURPLE * (1 - f)
    rgba = np.concatenate([rgb, alpha[..., None] * 255], -1)
    used = (rgba[..., 3] > 0) | (outer > 0)
    cols = np.where(used.any(0))[0]
    rws = np.where(used.any(1))[0]
    c0, c1 = (cols[0], cols[-1] + 1) if len(cols) else (x_org, x_org + 1)
    r0, r1 = (rws[0], rws[-1] + 1) if len(rws) else (base_row, base_row + 1)
    rgba = rgba[r0:r1, c0:c1]
    outer = outer[r0:r1, c0:c1]
    left = c0 - x_org
    return ((np.clip(rgba, 0, 255) + 0.5).astype(np.uint8), (np.clip(outer, 0, 1) * 255 + 0.5).astype(np.uint8),
            left, base_row - r0)


def render_set(font, wght, px, extra="!؟،×؛٪"):
    r = Renderer(font, px, wght)
    out = {}
    gs = glyph_set(extra="")
    for c in extra:
        gs[ord(c)] = (c, 0)
    for cp, (text, idx) in gs.items():
        cov, ox, by, adv = r.render(text, idx)
        rgba, outer, left, base = stylize(cov, ox, by, adv, form_of(cp))
        out[cp] = (rgba, outer, left, adv, base)
    # Lalezar has no black star. Draw the same five-point symbol used in
    # minigame instructions rather than falling back to the missing glyph.
    size = round(px * 0.55)
    radius = size / 2
    angles = np.arange(10) * np.pi / 5 - np.pi / 2
    distances = np.where(np.arange(10) % 2 == 0, radius, radius * 0.44)
    points = zip(radius + np.cos(angles) * distances, radius + np.sin(angles) * distances)
    star = Image.new("L", (size + 1, size + 1))
    ImageDraw.Draw(star).polygon(list(points), fill=255)
    advance = size + 4
    rgba, outer, left, base = stylize(np.asarray(star) / 255, 0, size + 1, advance, "isolated")
    out[ord("★")] = (rgba, outer, left, advance, base)
    return out
