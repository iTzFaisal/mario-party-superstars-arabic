"""preview.py OUT.png SIZE "markup text" [...]  - render text with the BUILT fonts the way the game engine does
(per-glyph cells, CWDH left/char width, baseline from TGLP), shadow font underneath.  SIZE = small|middle|large"""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
from arabic import convert  # noqa: E402
from ffnt import Ffnt  # noqa: E402
from markup import TOKEN_RE  # noqa: E402

_cache = {}


def load(path):
    if path not in _cache:
        f = Ffnt(open(path, "rb").read())
        _cache[path] = (f, f.cells())
    return _cache[path]


SRC = "work/x/font~font/Parts.lyt/Font/"


def chain(path):
    """game fallback chain: X_usen -> X -> X_extension"""
    name = os.path.basename(path).replace("_usen.ffnt", "")
    return [path, f"{SRC}{name}.ffnt", f"{SRC}{name.replace('_shadow', '')}_extension{'_shadow' if '_shadow' in name else ''}.ffnt"]


def lookup(path, ch):
    for p in chain(path):
        f, cells = load(p)
        if ord(ch) in cells:
            return f, cells[ord(ch)]
    f, cells = load(path)
    return f, cells[ord("?")]


def draw(path, text, canvas, x0, y0, color, line_feed=None):
    f, cells = load(path)
    lf = line_feed or f.finf.line_feed
    for li, line in enumerate(text.split("\n")):
        x = x0
        base = y0 + li * lf + f.finf.ascent
        for ch in line:
            gf, c = lookup(path, ch)
            img, (l, gw, cw) = c
            gx = x + l
            gy = base - gf.tglp.baseline
            a = img[:, :gw].astype(np.float32) / 255
            H, W = a.shape
            if gx < 0 or gy < 0 or gx + W > canvas.shape[1] or gy + H > canvas.shape[0]:
                x += cw
                continue
            reg = canvas[gy:gy + H, gx:gx + W]
            reg[:] = reg * (1 - a[..., None]) + np.array(color, np.float32) * a[..., None]
            x += cw
    return canvas


def render(text, size="middle", fonts="work/out_fonts", width=1400):
    vis = convert(text)
    vis = TOKEN_RE.sub(lambda m: chr(int(m.group(2), 16)) if m.group(1) == "i" else ("0" if m.group(1)[0] == "v" else ""), vis)
    reg = f"{fonts}/bqfont_{size}_usen.ffnt"
    shd = f"{fonts}/bqfont_{size}_shadow_usen.ffnt"
    f, _ = load(reg)
    n = vis.count("\n") + 1
    H = f.finf.line_feed * n + f.tglp.cell_h
    cv = np.zeros((H, width, 3), np.float32)
    cv[:] = (70, 120, 200)
    fs, _ = load(shd)
    # the shadow font's cells are padded: same pen positions, same baseline
    draw(shd, vis, cv, 23, 23, (40, 30, 20))
    draw(reg, vis, cv, 20, 20, (255, 255, 255))
    return Image.fromarray(cv.clip(0, 255).astype(np.uint8))


if __name__ == "__main__":
    out, size = sys.argv[1], sys.argv[2]
    ims = [render(t, size) for t in sys.argv[3:]]
    W = max(i.width for i in ims)
    H = sum(i.height for i in ims)
    c = Image.new("RGB", (W, H))
    y = 0
    for i in ims:
        c.paste(i, (0, y))
        y += i.height
    c.save(out)
    print(out, c.size)
