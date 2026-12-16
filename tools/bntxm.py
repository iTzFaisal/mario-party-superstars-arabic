"""Multi-texture BNTX reader (layout texture containers hold many BRTI textures).

  uv run tools/bntxm.py file.bntx [outdir]     list (and decode every texture to PNG)
"""
import struct
import sys

import numpy as np

from bntx import FMT, swz, td

ASTC = {0x2d: (4, 4), 0x2e: (5, 4), 0x2f: (5, 5), 0x30: (6, 5), 0x31: (6, 6), 0x32: (8, 5), 0x33: (8, 6),
        0x34: (8, 8), 0x35: (10, 5), 0x36: (10, 6), 0x37: (10, 8), 0x38: (10, 10), 0x39: (12, 10), 0x3a: (12, 12)}
FMT = dict(FMT)
for _k, (_bw, _bh) in ASTC.items():
    FMT[_k] = (f"ASTC{_bw}x{_bh}", _bw, _bh, 16)


class BTex:
    def __init__(s, buf, o, i):
        """o = BNTX header offset in buf, i = texture index"""
        s.o, s.i = o, i
        arr, = struct.unpack_from("<Q", buf, o + 0x28)
        bi, = struct.unpack_from("<Q", buf, o + arr + 8 * i)
        s.bi = bi = o + bi
        assert buf[bi:bi + 4] == b"BRTI", buf[bi:bi + 4]
        (s.flags, s.dim, s.tile, s.swiz, s.mips, s.samp, _, s.fmt, s.access, s.w, s.h, s.d, s.layers,
         s.tl) = struct.unpack_from("<BBHHHHHIIiiiii", buf, bi + 0x10)
        s.size, s.align = struct.unpack_from("<II", buf, bi + 0x50)
        s.comp = tuple(buf[bi + 0x58:bi + 0x5c])
        po, = struct.unpack_from("<Q", buf, bi + 0x70)
        s.mipo = [o + struct.unpack_from("<Q", buf, o + po + 8 * m)[0] for m in range(s.mips)]
        s.f = FMT.get(s.fmt >> 8, (f"fmt{s.fmt:#x}", 4, 4, 16))
        no, = struct.unpack_from("<Q", buf, bi + 0x60)
        ln, = struct.unpack_from("<H", buf, o + no)
        s.name = bytes(buf[o + no + 2:o + no + 2 + ln]).decode()
        s.srgb = (s.fmt & 0xFF) == 6

    def layout(s, m=0):
        n, bw, bh, bpp = s.f
        w = max(1, s.w >> m)
        h = max(1, s.h >> m)
        wb = (w + bw - 1) // bw
        hb = (h + bh - 1) // bh
        bhl = s.tl & 7
        while bhl > 0 and hb <= (8 << bhl) // 2:
            bhl -= 1
        return w, h, wb, hb, bpp, bhl

    def mip_size(s, m):
        end = s.mipo[m + 1] if m + 1 < s.mips else s.mipo[0] + s.size
        return end - s.mipo[m]

    def linear(s, buf, m=0):
        w, h, wb, hb, bpp, bhl = s.layout(m)
        if s.tile == 1:
            raise NotImplementedError("linear tiling")
        off = swz(wb, hb, bpp, bhl)
        a = np.frombuffer(buf, np.uint8)[s.mipo[m]:]
        need = int(off.max()) + bpp
        if len(a) < need:
            a = np.pad(a, (0, need - len(a)))
        return a[(off[..., None] + np.arange(bpp))].reshape(-1).tobytes()

    def decode(s, buf, m=0):
        """-> RGBA uint8 [h, w, 4]"""
        w, h, wb, hb, bpp, bhl = s.layout(m)
        lin = s.linear(buf, m)
        n = s.f[0]
        if n == "RGBA8":
            return np.frombuffer(lin, np.uint8).reshape(h, w, 4).copy()
        if n == "R8":
            return np.repeat(np.frombuffer(lin, np.uint8).reshape(h, w, 1), 4, 2)
        if n.startswith("ASTC"):
            bw, bh = s.f[1], s.f[2]
            W, H = wb * bw, hb * bh
            return np.frombuffer(td.decode_astc(lin, W, H, bw, bh), np.uint8).reshape(H, W, 4)[:h, :w, [2, 1, 0, 3]].copy()
        fn = getattr(td, "decode_" + n.lower())
        W, H = wb * 4, hb * 4
        return np.frombuffer(fn(lin, W, H), np.uint8).reshape(H, W, 4)[:h, :w, [2, 1, 0, 3]].copy()


def textures(buf, o=0):
    assert buf[o:o + 4] == b"BNTX"
    cnt, = struct.unpack_from("<I", buf, o + 0x24)
    return [BTex(buf, o, i) for i in range(cnt)]


if __name__ == "__main__":
    import os
    from PIL import Image
    b = open(sys.argv[1], "rb").read()
    for t in textures(b):
        print(t.i, t.name, t.f[0], t.w, t.h, "mips", t.mips, "comp", t.comp, "fmt", hex(t.fmt))
        if len(sys.argv) > 2:
            os.makedirs(sys.argv[2], exist_ok=True)
            try:
                Image.fromarray(t.decode(b)).save(os.path.join(sys.argv[2], t.name + ".png"))
            except Exception as e:
                print("  decode failed", e)
