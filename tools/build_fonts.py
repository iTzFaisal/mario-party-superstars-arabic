"""Build the Arabic-capable Latin bitmap fonts -> work/out_fonts/*.bffnt

Font chains (Archive/font_holder.nx.bea -> fonts/holder_layout.lyt -> fcpx/*.bfcpx):
  hsfont_small/middle/large = [X_extension (icons), X_rodinntlg (Japanese), X_newrodin (Latin)]
  hsfont_emote_00 = [emote_01 (Latin), emote_00 (Japanese)]
No font in a chain has Arabic, so the Arabic presentation forms are added to the Latin fonts (*_newrodin,
hsfont_emote_01) in Archive/Parts_jpuseu.lyt.nx.bea. No shadow fonts in this game (shadows come from the layouts).
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from arfont import Renderer, glyph_set  # noqa: E402
from ffnt import Ffnt  # noqa: E402
from ffnt_build import build_ffnt  # noqa: E402
from descent_fix import fit_descent, raise_isolated, squash_descent  # noqa: E402
from mario_glyphs import form_of  # noqa: E402

SRC = "work/x/Parts_jpuseu.lyt/Parts.lyt/Font/"
OUT = "work/out_fonts/"
FONT, WGHT = "NotoKufiArabic", 800
SCALE = 1.05  # Arabic alef height relative to the Latin cap height
EXCL = 0x01C3
FONTS = ["hsfont_small_newrodin", "hsfont_middle_newrodin", "hsfont_large_newrodin", "hsfont_emote_01"]


def cap_height(f):
    cell = f.cells()[ord("H")][0]
    rows = np.where(cell.max(1) > 128)[0]
    return rows[-1] - rows[0] + 1


def alef_em():
    r = Renderer(FONT, WGHT, 200)
    cov = r.render("ا", 0)[0]
    rows = np.where(cov.max(1) > 0.5)[0]
    return (rows[-1] - rows[0] + 1) / 200


def orig_glyphs(f):
    """original glyphs in index order: (codes, img, widths)"""
    cells = f.cells()
    W = f.widths()
    inv = {}
    for c, gi in f.cmap.items():
        inv.setdefault(gi, []).append(c)
    by_gi = {gi: cells[cs[0]][0] for gi, cs in inv.items()}
    n = max(W) + 1
    out = []
    for gi in range(n):
        img = by_gi.get(gi)
        if img is None:
            img = np.zeros((f.tglp.cell_h, f.tglp.cell_w), np.uint8)
        out.append((inv.get(gi, []), img, W.get(gi, (0, 0, 0))))
    return out


def place(glyphs, cell_w, cell_h, base, old_base, ar):
    """re-place original cells into the new cell size (shifted down by the baseline change), then add Arabic."""
    out = []
    dy = base - old_base
    for codes, img, w in glyphs:
        c = np.zeros((cell_h, cell_w), np.uint8)
        h, ww = img.shape
        c[dy:dy + h, :ww] = img
        out.append((codes, c, w))
    for cp, (cov, ox, top, adv) in sorted(ar.items()):
        c = np.zeros((cell_h, cell_w), np.float32)
        h, w = cov.shape
        y = base - top
        c[max(0, y):y + h, :w] = cov[max(0, -y):cell_h - y, :cell_w]
        out.append(([cp], (np.clip(c, 0, 1) * 255 + 0.5).astype(np.uint8), (-ox, min(w, cell_w), adv)))
    return out


def build_one(name, aem):
    f = Ffnt(open(f"{SRC}{name}.bffnt", "rb").read())
    t = f.tglp
    cap = cap_height(f)
    px = cap * SCALE / aem
    r = Renderer(FONT, WGHT, px)
    ar = {cp: r.render(text, i) for cp, (text, i) in glyph_set().items() if cp not in f.cmap}
    limit = f.finf.height - f.finf.ascent  # rows below the baseline the game shows (see descent_fix.py)
    ar = {cp: (fit_descent(cov, top, limit), ox, top, adv) for cp, (cov, ox, top, adv) in ar.items()}
    for cp, (cov, ox, top, adv) in list(ar.items()):
        if form_of(cp) == "isolated":
            cov, top = raise_isolated(cov, top, limit)
        ar[cp] = (squash_descent(cov, top, limit), ox, top, adv)
    asc = max(top for _, _, top, _ in ar.values())
    desc = max(cov.shape[0] - top for cov, _, top, _ in ar.values())
    wid = max(cov.shape[1] for cov, _, _, _ in ar.values())
    base = max(t.baseline, asc)
    cell_h = base + max(t.cell_h - t.baseline, desc)
    cell_w = max(t.cell_w, wid)
    og = orig_glyphs(f)
    for codes, _, _ in og:  # U+01C3 = "!" (telop strings use it; raised in the telop font, plain "!" here)
        if ord("!") in codes and EXCL not in f.cmap:
            codes.append(EXCL)
    g = place(og, cell_w, cell_h, base, t.baseline, ar)
    data = build_ffnt(f, g, cell_w, cell_h, base, max(t.max_char_w, max(a[3] for a in ar.values())))
    open(f"{OUT}{name}.bffnt", "wb").write(data)
    print(f"{name}: cap {cap} px {px:.1f} cell {(t.cell_w, t.cell_h, t.baseline)} -> {(cell_w, cell_h, base)} "
          f"{len(g)} glyphs, {len(data)} bytes")
    return data


def main():
    os.makedirs(OUT, exist_ok=True)
    aem = alef_em()
    for name in FONTS:
        build_one(name, aem)


if __name__ == "__main__":
    main()
