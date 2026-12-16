"""Render Arabic presentation-form glyphs (and a few extras) with HarfBuzz + FreeType."""
import os
import re
import unicodedata
from functools import lru_cache

import freetype
import numpy as np
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

SS = 4  # supersampling


@lru_cache(None)
def font_file(name, wght):
    src = f"fonts/{name}.ttf"
    dst = f"work/fontcache/{name}-{wght}.ttf"
    if not os.path.exists(dst):
        os.makedirs("work/fontcache", exist_ok=True)
        f = TTFont(src)
        instancer.instantiateVariableFont(f, {"wght": wght}, inplace=True)
        f.save(dst)
    return dst


def glyph_set():
    """-> {codepoint: (string to shape, index of target char in that string)}"""
    out = {}
    for cp in range(0xFE70, 0xFEFD):
        d = unicodedata.decomposition(chr(cp))
        m = re.match(r"<(isolated|final|initial|medial)> (.*)", d)
        if not m:
            continue
        base = "".join(chr(int(x, 16)) for x in m.group(2).split())
        if not ("ء" <= base[0] <= "ي"):
            continue  # harakat forms etc.
        form = m.group(1)
        pre = "‍" if form in ("final", "medial") else ""
        post = "‍" if form in ("initial", "medial") else ""
        out[cp] = (pre + base + post, len(pre))
    for c in "،؛؟٪":
        out[ord(c)] = (c, 0)
    return out


class Renderer:
    def __init__(self, name, wght, px):
        self.path = font_file(name, wght)
        self.px = px
        self.ft = freetype.Face(self.path)
        self.ft.set_char_size(int(round(px * SS * 64)), 0, 72, 72)
        self.hbf = hb.Font(hb.Face(hb.Blob.from_file_path(self.path)))
        self.upem = self.hbf.face.upem

    def _bitmap(self, gid):
        self.ft.load_glyph(gid, freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_RENDER)
        g = self.ft.glyph
        b = g.bitmap
        a = np.array(b.buffer, np.uint8).reshape(b.rows, b.pitch)[:, :b.width] if b.rows else np.zeros((0, 0), np.uint8)
        return a, g.bitmap_left, g.bitmap_top

    def render(self, text, target):
        """-> (coverage float [h,w] at 1x, ox, top, advance)
        coverage column ox is the pen origin; row `top` is the baseline; advance in whole px."""
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hbf, buf, {"kern": True, "liga": True})
        k = self.px * SS / self.upem
        items, x = [], 0.0
        # glyphs come in visual (LTR) order; keep those of the target cluster
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            if info.cluster == target or (text[target] == "ل" and info.cluster == target + 1 and len(text) > target + 1 and text[target + 1] in "آأإا"):
                items.append((info.codepoint, x + pos.x_offset * k, pos.y_offset * k))
                x += pos.x_advance * k
        adv_ss = x
        bms = [(self._bitmap(g), gx, gy) for g, gx, gy in items]
        x0 = min([gx + l for (a, l, t), gx, gy in bms if a.size] + [0])
        x1 = max([gx + l + a.shape[1] for (a, l, t), gx, gy in bms if a.size] + [adv_ss])
        y0 = min([-(gy + t) for (a, l, t), gx, gy in bms if a.size] + [0])  # top (negative = above baseline)
        y1 = max([-(gy + t) + a.shape[0] for (a, l, t), gx, gy in bms if a.size] + [0])
        ox = int(np.floor(x0 / SS))  # in px, <=0
        oy = int(np.floor(y0 / SS))
        W = int(np.ceil(x1 / SS)) - ox + 1
        H = int(np.ceil(y1 / SS)) - oy + 1
        c = np.zeros((H * SS, W * SS), np.float32)
        for (a, l, t), gx, gy in bms:
            if not a.size:
                continue
            px = int(round(gx + l)) - ox * SS
            py = int(round(-(gy + t))) - oy * SS
            d = c[py:py + a.shape[0], px:px + a.shape[1]]
            np.maximum(d, a[:d.shape[0], :d.shape[1]] / 255.0, out=d)
        cov = c.reshape(H, SS, W, SS).mean((1, 3))
        # trim empty columns on the right / rows
        return cov, -ox, -oy, int(round(adv_ss / SS))


def render_set(name, wght, px):
    r = Renderer(name, wght, px)
    out = {}
    for cp, (text, idx) in glyph_set().items():
        out[cp] = r.render(text, idx)
    return out
