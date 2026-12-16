"""SARC (little endian) reader / writer for the game's .lyt layout archives (inside BEA files).

  uv run tools/sarc.py file.lyt [outdir]     list (and extract)
"""
import struct
import sys


class Sarc:
    def __init__(self, data: bytes):
        self.data = d = bytes(data)
        assert d[:4] == b"SARC", d[:4]
        hl, bom, size, self.data_off, ver = struct.unpack_from("<HHIIH", d, 4)
        assert bom == 0xFEFF
        self.version = ver
        p = hl
        assert d[p:p + 4] == b"SFAT"
        _, n, self.mult = struct.unpack_from("<HHI", d, p + 4)
        self.nodes = []  # (hash, attr, start, end)
        for i in range(n):
            self.nodes.append(struct.unpack_from("<IIII", d, p + 0xC + 16 * i))
        sf = p + 0xC + 16 * n
        assert d[sf:sf + 4] == b"SFNT"
        self.names_off = sf + 8
        self.files = {}  # name -> bytes (insertion = node order)
        self.order = []
        for h, attr, s, e in self.nodes:
            noff = self.names_off + (attr & 0xFFFF) * 4
            name = d[noff:d.index(b"\0", noff)].decode("utf-8")
            self.files[name] = d[self.data_off + s:self.data_off + e]
            self.order.append(name)

    def build(self, replace=None) -> bytes:
        """Rebuild with replaced file bodies. Header, SFAT order, names and alignment of the original are kept:
        every file starts at the original's alignment (the max power of two that divides its original offset, >= 4)."""
        replace = replace or {}
        d = self.data
        out = bytearray(d[:self.data_off])
        nodes = []
        for (h, attr, s, e), name in zip(self.nodes, self.order):
            body = replace.get(name, self.files[name])
            al = 1
            while al < 0x2000 and s % (al * 2) == 0:
                al *= 2
            al = max(al, 4) if s else 1
            # first file may start at 0
            rel = len(out) - self.data_off
            pad = (-rel) % al if s else 0
            out += b"\0" * pad
            ns = len(out) - self.data_off
            out += body
            nodes.append((h, attr, ns, ns + len(body)))
        p = struct.unpack_from("<H", d, 4)[0]
        for i, n in enumerate(nodes):
            struct.pack_into("<IIII", out, p + 0xC + 16 * i, *n)
        struct.pack_into("<I", out, 8, len(out))
        return bytes(out)


if __name__ == "__main__":
    import os
    s = Sarc(open(sys.argv[1], "rb").read())
    for n in s.order:
        print(len(s.files[n]), n)
    if len(sys.argv) > 2:
        for n, b in s.files.items():
            p = os.path.join(sys.argv[2], n)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, "wb").write(b)
