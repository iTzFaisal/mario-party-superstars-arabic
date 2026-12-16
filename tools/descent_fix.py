"""Keep Arabic glyphs inside the font's visible descent.

The game cuts glyph pixels further below the baseline than the original font's descent (FINF height - ascent):
seen in-game as the dots of isolated ي disappearing in small labels. Detached parts that lie entirely below the
baseline (dots of ي، ب، ج...) and cross the limit are moved up just enough; the main letter body is not touched.
"""
import numpy as np
from scipy import ndimage


def squash_descent(cov, base_row, limit):
    """last resort: vertically compress the part below the baseline so the glyph ends at the limit
    (the baseline itself - where joined letters connect - does not move)."""
    rows = np.where((cov > 0.15).any(1))[0]
    if not len(rows):
        return cov
    bot = rows[-1]
    end = base_row + limit
    if bot <= end or bot <= base_row:
        return cov
    out = cov.copy()
    out[base_row + 1:] = 0
    n_src = bot - base_row
    n_dst = end - base_row
    src = cov[base_row:bot + 1]
    for j in range(1, n_dst + 1):
        y = j * n_src / n_dst
        y0 = int(np.floor(y))
        t = y - y0
        a = src[y0]
        b = src[min(y0 + 1, n_src)]
        out[base_row + j] = a * (1 - t) + b * t
    return out


def raise_isolated(cov, base_row, limit, max_shift=8):
    """isolated forms join nothing: lift the whole glyph (up to max_shift px) so it ends at the limit.
    Returns (cov, new_base_row): same pixels, baseline row moved down = glyph drawn higher."""
    rows = np.where((cov > 0.15).any(1))[0]
    if not len(rows):
        return cov, base_row
    over = rows[-1] - (base_row + limit)
    if over <= 0:
        return cov, base_row
    return cov, base_row + min(over, max_shift)


def fit_descent(cov, base_row, limit, gap=1):
    """cov: coverage [h, w] float 0..1, base_row: baseline row in cov, limit: max rows below the baseline.
    Returns a new coverage array (same shape)."""
    lab, n = ndimage.label(cov > 0.15)
    if n < 2:
        return cov
    out = cov.copy()
    max_row = base_row + limit
    sizes = ndimage.sum(np.ones_like(cov), lab, range(1, n + 1))
    body = 1 + int(np.argmax(sizes))
    for i in range(1, n + 1):
        if i == body:
            continue
        rows = np.where((lab == i).any(1))[0]
        top, bot = rows[0], rows[-1]
        if top <= base_row or bot <= max_row:
            continue
        shift = bot - max_row
        # do not move a dot into the letter body: stop `gap` px below the body pixels in those columns
        cols = np.where((lab == i).any(0))[0]
        body_rows = np.where((lab[:, cols] == body).any(1))[0]
        below = body_rows[body_rows < top]
        if len(below):
            shift = min(shift, max(0, top - (below[-1] + 1 + gap)))
        if shift <= 0:
            continue
        m = lab == i
        part = np.where(m, cov, 0)
        out[m] = 0
        moved = np.zeros_like(cov)
        moved[:-shift] = part[shift:]
        np.maximum(out, moved, out=out)
    return out
