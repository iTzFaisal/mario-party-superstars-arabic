"""Minimal reader/rebuilder for Bezel Engine Archive (SCNE / .bea) files."""
import struct
import sys
from dataclasses import dataclass, field

import zstandard


@dataclass
class Asset:
    pos: int          # offset of ASST header in file
    name: str
    unk: int          # u32 at +0x10 (two u16s)
    csize: int
    usize: int
    unk20: int
    hash: bytes       # 16 bytes at +0x28
    offset: int
    name_off: int
    raw: bytes = b""  # compressed data as in file
    offpos: int = 0   # file offset of the u64 data-offset field

    @property
    def compressed(self) -> bool:
        return self.csize != 0 and self.csize != self.usize or self.raw[:4] == b"\x28\xb5\x2f\xfd"

    def data(self) -> bytes:
        if self.raw[:4] == b"\x28\xb5\x2f\xfd":
            return zstandard.ZstdDecompressor().decompress(self.raw, max_output_size=max(self.usize, 1 << 20))
        return self.raw


def read_str(buf, off):
    n = struct.unpack_from("<H", buf, off)[0]
    return buf[off + 2: off + 2 + n].decode("utf-8")


class Bea:
    def __init__(self, path):
        self.path = path
        self.buf = bytearray(open(path, "rb").read())
        b = self.buf
        assert b[:4] == b"SCNE"
        self.assets: list[Asset] = []
        rlt = struct.unpack_from("<I", b, 0x18)[0]
        pos = 0
        while True:
            pos = b.find(b"ASST", pos, rlt)
            if pos < 0:
                break
            # ASST record: +0x04 u32 record size: 0x48 (Jamboree, with 16-byte hash) or 0x30 (older, e.g.
            # Mario Party Superstars: no hash, data offset at +0x20, name offset at +0x28)
            rec = struct.unpack_from("<I", b, pos + 4)[0]
            unk = struct.unpack_from("<I", b, pos + 0x10)[0]
            csize = struct.unpack_from("<I", b, pos + 0x14)[0]
            usize = struct.unpack_from("<I", b, pos + 0x18)[0]
            if rec == 0x30:
                unk20, h = 0, b""
                off, noff = struct.unpack_from("<QQ", b, pos + 0x20)
                offpos = pos + 0x20
            else:
                unk20 = struct.unpack_from("<Q", b, pos + 0x20)[0]
                h = bytes(b[pos + 0x28: pos + 0x38])
                off, noff = struct.unpack_from("<QQ", b, pos + 0x38)
                offpos = pos + 0x38
            name = read_str(b, noff)
            a = Asset(pos, name, unk, csize, usize, unk20, h, off, noff)
            a.offpos = offpos
            a.raw = bytes(b[off: off + csize])
            self.assets.append(a)
            pos += rec
        self.rlt = struct.unpack_from("<I", b, 0x18)[0]
        self.v30 = bool(self.assets) and struct.unpack_from("<I", b, self.assets[0].pos + 4)[0] == 0x30
        assert b[self.rlt:self.rlt + 4] == b"_RLT"

    def get(self, name) -> Asset:
        for a in self.assets:
            if a.name == name:
                return a
        raise KeyError(name)

    def save(self, path, replacements: dict[str, bytes], level=19):
        """Rebuild with replaced (uncompressed) asset data."""
        # Layout: header | ASST[] | _DIC | _STR | _RLT | data blobs (16-aligned)
        b = bytearray(self.buf)
        first = min(a.offset for a in self.assets)
        assert self.rlt < first
        out = bytearray(b[:first])
        cctx = zstandard.ZstdCompressor(level=level)
        out_started = False
        for a in sorted(self.assets, key=lambda a: a.offset):
            if a.name in replacements:
                data = replacements[a.name]
                raw = cctx.compress(data) if a.raw[:4] == b"\x28\xb5\x2f\xfd" else data
                usize = len(data)
            else:
                raw, usize = a.raw, a.usize
            if self.v30 and out_started:
                out.append(0)  # older BEA: every blob is followed by a NUL, then 16-aligned
            while len(out) % 16:
                out.append(0)
            off = len(out)
            out += raw
            out_started = True
            struct.pack_into("<I", out, a.pos + 0x14, len(raw))
            struct.pack_into("<I", out, a.pos + 0x18, usize)
            struct.pack_into("<Q", out, a.offpos, off)
        if self.v30:
            out.append(0)
        else:
            while len(out) % 16:
                out.append(0)
        open(path, "wb").write(out)


if __name__ == "__main__":
    bea = Bea(sys.argv[1])
    print("rlt", hex(bea.rlt), "size", hex(len(bea.buf)))
    for a in bea.assets:
        print(f"{a.name}\tc={a.csize}\tu={a.usize}\tunk={a.unk:#x}\tu20={a.unk20:#x}\toff={a.offset:#x}\th={a.hash.hex()}")
    if len(sys.argv) > 2:
        import os
        for a in bea.assets:
            p = os.path.join(sys.argv[2], a.name)
            os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
            open(p, "wb").write(a.data())
