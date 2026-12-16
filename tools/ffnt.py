"""FFNT (NX bffnt v4.1) reader / writer.

Layout of the game's fonts:  FFNT header | FINF | TGLP (+ embedded BNTX sheet texture at 0x1000) | CWDH | CMAP...
"""
import struct
from dataclasses import dataclass, field

import numpy as np

from bntx import Tex


@dataclass
class Finf:
    font_type: int
    height: int
    width: int
    ascent: int
    line_feed: int
    alt_char: int
    default_left: int
    default_glyph_w: int
    default_char_w: int
    encoding: int


@dataclass
class Tglp:
    cell_w: int
    cell_h: int
    sheet_count: int
    max_char_w: int
    sheet_size: int
    baseline: int
    fmt: int
    cols: int
    rows: int
    sheet_w: int
    sheet_h: int
    data_off: int


class Ffnt:
    def __init__(self, data: bytes):
        self.data = d = bytes(data)
        assert d[:4] == b"FFNT"
        self.version = struct.unpack_from("<I", d, 8)[0]
        p = 0x14
        assert d[p:p + 4] == b"FINF"
        (ft, h, w, asc, lf, alt, dl, dg, dc, enc, ptg, pcw, pcm) = struct.unpack_from("<BBBBHHbBBBIII", d, p + 8)
        self.finf = Finf(ft, h, w, asc, lf, alt, dl, dg, dc, enc)
        self.p_tglp, self.p_cwdh, self.p_cmap = ptg, pcw, pcm
        t = ptg - 8
        assert d[t:t + 4] == b"TGLP"
        self.tglp_size = struct.unpack_from("<I", d, t + 4)[0]
        v = struct.unpack_from("<BBBBIHHHHHHI", d, t + 8)
        self.tglp = Tglp(*v)
        self.tex = Tex(d, self.tglp.data_off)
        # widths: list of (first, last, [(left, glyph_w, char_w)])
        self.cwdh = []
        p = pcw - 8
        while p > 0:
            assert d[p:p + 4] == b"CWDH", d[p:p + 4]
            size = struct.unpack_from("<I", d, p + 4)[0]
            first, last, nxt = struct.unpack_from("<HHI", d, p + 8)
            ws = [struct.unpack_from("<bBB", d, p + 0x10 + 3 * i) for i in range(last - first + 1)]
            self.cwdh.append((first, last, ws))
            p = nxt - 8 if nxt else 0
        # char map: code -> glyph index
        self.cmap = {}
        p = pcm - 8
        while p > 0:
            assert d[p:p + 4] == b"CMAP", d[p:p + 4]
            first, last, method, nxt = struct.unpack_from("<IIHxxI", d, p + 8)
            q = p + 0x18
            if method == 0:  # direct
                base = struct.unpack_from("<H", d, q)[0]
                for c in range(first, last + 1):
                    self.cmap[c] = base + c - first
            elif method == 1:  # table
                for c in range(first, last + 1):
                    g = struct.unpack_from("<H", d, q + 2 * (c - first))[0]
                    if g != 0xFFFF:
                        self.cmap[c] = g
            elif method == 2:  # scan
                n = struct.unpack_from("<I", d, q)[0]
                for i in range(n):
                    c, g = struct.unpack_from("<IHxx", d, q + 4 + 8 * i)
                    self.cmap[c] = g
            else:
                raise ValueError(method)
            p = nxt - 8 if nxt else 0
        self.extra = d[self._end_of_known():]  # KRNG etc.

    def _end_of_known(self):
        return len(self.data)

    def widths(self):
        out = {}
        for first, last, ws in self.cwdh:
            for i, w in enumerate(ws):
                out[first + i] = w
        return out

    def layer_size(self):
        t = self.tex
        return t.size // t.layers

    def sheet(self, i=0) -> np.ndarray:
        """decode one glyph sheet (texture array layer) -> single channel uint8, upright (row 0 = top)"""
        t = self.tex
        assert i < t.layers
        ls = self.layer_size()
        o = t.mipo[0] + i * ls
        buf = self.data[:t.mipo[0]] + self.data[o:o + ls]
        a = t.decode(buf)
        ch = 2 if self.tglp.fmt == 12 else 3  # BC4 -> red (decode returns BGRA->RGBA swapped), BC7 -> alpha
        return a[::-1, :, 0 if self.tglp.fmt == 12 else 3].copy()

    def sheets(self):
        return [self.sheet(i) for i in range(self.tglp.sheet_count)]

    def cells(self):
        """-> {code: (cell image uint8 [cell_h, cell_w], (left, glyph_w, char_w))}"""
        sh = self.sheets()
        W = self.widths()
        t = self.tglp
        out = {}
        for code, gi in self.cmap.items():
            s, x, y = self.glyph_rect(gi)
            out[code] = (sh[s][y:y + t.cell_h, x:x + t.cell_w], W.get(gi, (self.finf.default_left, self.finf.default_glyph_w, self.finf.default_char_w)))
        return out

    def glyph_rect(self, gi):
        t = self.tglp
        per = t.cols * t.rows
        s, r = divmod(gi, per)
        row, col = divmod(r, t.cols)
        # cells are separated by 1px lines
        x = col * (t.cell_w + 1) + 1
        y = row * (t.cell_h + 1) + 1
        return s, x, y
