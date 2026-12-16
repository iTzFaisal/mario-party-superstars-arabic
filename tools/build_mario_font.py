"""Add Arabic to the decorative telop font pair -> work/out_fonts/hsfont_mario.bffnt + hsfont_mario_out.bffnt

The telop layouts (START!, FINISH!, Win!, Chance Time, Congratulations...) draw the text twice: hsfont_mario_out
(black outer outline, BC4) behind hsfont_mario (gradient fill + purple outline, BC7 sRGB). Arabic glyphs are drawn
with Lalezar by tools/mario_glyphs.py in the same style and added to both fonts with identical advances.

Only the presentation forms used by telop strings (ids containing "_tlp" + TELOP_IDS) are added, to keep the
texture size close to the original (every BC7 sheet is 1 MB of GPU memory).
"""
import glob
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from arabic_visual import convert  # noqa: E402
from ffnt import Ffnt  # noqa: E402
from ffnt_build import build_ffnt  # noqa: E402
from glyph_render import Renderer  # noqa: E402
from markup import PH_RE, TOKEN_RE  # noqa: E402
from mario_glyphs import render_set  # noqa: E402

SRC = "work/x/Parts.lyt/Parts.lyt/Font/"
OUT = "work/out_fonts/"
FONT, WGHT = "fonts/Lalezar-Regular.ttf", None
LATIN_CAP = 116   # fill height of Latin capitals in hsfont_mario (H: rows 61..180 incl. overshoot)
SCALE = 1.0
EXCL = 0x01C3  # "ǃ": telop strings use it instead of "!" (Arabic baseline in this font, plain "!" elsewhere)
TELOP_IDS = ("hsmn_ED/mn_ED_thankyou", "hs_bd00/bd00_tlp_Congratulations")


def telop_chars():
    ar = {}
    for p in sorted(glob.glob("text/ar_*.json")):
        ar.update(json.load(open(p, encoding="utf-8")))
    en = json.load(open("text/en.json", encoding="utf-8"))
    fix = json.load(open("text/fixups.json", encoding="utf-8"))
    chars = set()
    for key, entry in en.items():
        if not any(is_telop(ref) for ref in entry["refs"]):
            continue
        text = fix.get(key, ar.get(key, ""))
        for old, new in fix.get("_replace", []):
            text = text.replace(old, new)
        vis = convert(PH_RE.sub("{n:0}", text))
        chars |= set(TOKEN_RE.sub("", vis).replace("{n:0}", ""))
    return {ord(c) for c in chars if ord(c) > 0x7F}


def is_telop(ref):
    return "_tlp" in ref or ref.removeprefix("EU:").startswith(TELOP_IDS)


def rgba_cells(f):
    """{glyph index: RGBA cell [cell_h, cell_w, 4]} for a BC7 font"""
    t = f.tex
    ls = f.layer_size()
    sheets = {}
    out = {}
    tg = f.tglp
    inv = {}
    for c, gi in f.cmap.items():
        inv.setdefault(gi, c)
    n = max(f.widths()) + 1
    for gi in range(n):
        s, x, y = f.glyph_rect(gi)
        if s >= tg.sheet_count:
            continue
        if s not in sheets:
            buf = f.data[:t.mipo[0]] + f.data[t.mipo[0] + s * ls:t.mipo[0] + (s + 1) * ls]
            sheets[s] = t.decode(buf)[::-1]
        out[gi] = sheets[s][y:y + tg.cell_h, x:x + tg.cell_w]
    return out


def glyph_list(f, cells_by_gi, rgba):
    W = f.widths()
    inv = {}
    for c, gi in f.cmap.items():
        inv.setdefault(gi, []).append(c)
    n = max(W) + 1
    t = f.tglp
    out = []
    for gi in range(n):
        img = cells_by_gi.get(gi)
        if img is None:
            img = np.zeros((t.cell_h, t.cell_w, 4) if rgba else (t.cell_h, t.cell_w), np.uint8)
        out.append((inv.get(gi, []), img, W.get(gi, (0, 0, 0))))
    return out


def regrid(glyphs, cell_w, cell_h, dy, rgba):
    out = []
    for codes, img, w in glyphs:
        c = np.zeros((cell_h, cell_w, 4) if rgba else (cell_h, cell_w), np.uint8)
        h, ww = img.shape[:2]
        c[dy:dy + h, :ww] = img
        out.append((codes, c, w))
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    col = Ffnt(open(SRC + "hsfont_mario.bffnt", "rb").read())
    out = Ffnt(open(SRC + "hsfont_mario_out.bffnt", "rb").read())
    need = sorted(c for c in telop_chars() if c not in col.cmap and c != EXCL)
    r0 = Renderer(FONT, 200, WGHT)
    cov = r0.render("ا", 0)[0]
    rr = np.where(cov.max(1) > 0.5)[0]
    px = LATIN_CAP * SCALE / ((rr[-1] - rr[0] + 1) / 200)
    tc, to = col.tglp, out.tglp
    # TGLP cell sizes are u8: shrink until every Arabic glyph (with outlines) fits the original cell height
    while True:
        allg = render_set(FONT, WGHT, px)
        allg[EXCL] = allg[ord("!")]   # raised exclamation mark for Arabic telops
        ar = {cp: allg[cp] for cp in need + [EXCL] if cp in allg}
        asc = max(g[4] for g in ar.values())
        desc = max(g[0].shape[0] - g[4] for g in ar.values())
        wid = max(g[0].shape[1] for g in ar.values())
        if asc + desc <= tc.cell_h - 2 and wid <= 254:
            break
        px *= 0.97
    missing = [chr(c) for c in need if c not in allg]
    if missing:
        print("WARNING no telop glyph for", missing)
    # Arabic sits RAISE px above the Latin baseline so its descenders fit the cell
    raise_ = max(0, tc.baseline + desc - tc.cell_h, (to.baseline + desc) - to.cell_h)
    base_c, ch_c, cw_c = tc.baseline, tc.cell_h, max(tc.cell_w, wid)
    assert base_c - raise_ - asc >= 0
    gl_c = regrid(glyph_list(col, rgba_cells(col), True), cw_c, ch_c, base_c - tc.baseline, True)
    # outline font (BC4 coverage)
    ocells = out.cells()
    by_gi = {out.cmap[c]: img for c, (img, _) in ocells.items()}
    base_o, ch_o, cw_o = to.baseline, to.cell_h, max(to.cell_w, wid)
    assert base_o - raise_ - asc >= 0 and base_o - raise_ + desc <= ch_o
    gl_o = regrid(glyph_list(out, by_gi, False), cw_o, ch_o, base_o - to.baseline, False)
    for cp, (rgba, outer, left, adv, base) in sorted(ar.items()):
        h, w = outer.shape
        c = np.zeros((ch_c, cw_c, 4), np.uint8)
        y = base_c - raise_ - base
        c[y:y + h, :w] = rgba
        gl_c.append(([cp], c, (left, w, adv)))
        o = np.zeros((ch_o, cw_o), np.uint8)
        y = base_o - raise_ - base
        o[y:y + h, :w] = outer
        gl_o.append(([cp], o, (left, w, adv)))
    mx = max([tc.max_char_w] + [g[3] for g in ar.values()])
    open(OUT + "hsfont_mario.bffnt", "wb").write(build_ffnt(col, gl_c, cw_c, ch_c, base_c, mx))
    open(OUT + "hsfont_mario_out.bffnt", "wb").write(build_ffnt(out, gl_o, cw_o, ch_o, base_o, mx))
    print(f"telop font: {len(ar)} Arabic glyphs, px {px:.0f}, raised {raise_}px; colour cell {(tc.cell_w, tc.cell_h, tc.baseline)} -> "
          f"{(cw_c, ch_c, base_c)}, outline cell {(to.cell_w, to.cell_h, to.baseline)} -> {(cw_o, ch_o, base_o)}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
