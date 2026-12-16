"""Rebuild a Bezel Engine Archive (.bea, older 0x30-byte ASST layout used by Mario Party Superstars).

Only what the installer needs: list the assets of an archive, decompress one, and write a copy of the
archive with a few assets replaced. The output is byte-identical to tools/bea.py's writer.
"""
import struct

import zstandard

ZSTD_MAGIC = b"\x28\xb5\x2f\xfd"


def _read_str(buf, off):
    n = struct.unpack_from("<H", buf, off)[0]
    return buf[off + 2: off + 2 + n].decode("utf-8")


class Archive:
    def __init__(self, data: bytes):
        self.data = bytes(data)
        b = self.data
        if b[:4] != b"SCNE":
            raise ValueError("not a Bezel Engine archive")
        self.rlt = struct.unpack_from("<I", b, 0x18)[0]
        if b[self.rlt:self.rlt + 4] != b"_RLT":
            raise ValueError("archive has no _RLT table")
        self.assets = []
        pos = 0
        while True:
            pos = b.find(b"ASST", pos, self.rlt)
            if pos < 0:
                break
            rec = struct.unpack_from("<I", b, pos + 4)[0]
            if rec != 0x30:
                raise ValueError(f"unsupported ASST record size {rec:#x} (expected the 0x30 Superstars layout)")
            csize, usize = struct.unpack_from("<II", b, pos + 0x14)
            off, noff = struct.unpack_from("<QQ", b, pos + 0x20)
            self.assets.append({
                "pos": pos, "name": _read_str(b, noff), "csize": csize, "usize": usize,
                "offset": off, "offpos": pos + 0x20, "raw": b[off:off + csize],
            })
            pos += rec
        if not self.assets:
            raise ValueError("archive has no assets")
        self.first = min(a["offset"] for a in self.assets)
        if self.rlt >= self.first:
            raise ValueError("unexpected archive layout")

    def compressed(self, name: str) -> bool:
        for a in self.assets:
            if a["name"] == name:
                return a["raw"][:4] == ZSTD_MAGIC
        raise KeyError(name)

    def asset_data(self, name: str) -> bytes:
        for a in self.assets:
            if a["name"] == name:
                if a["raw"][:4] == ZSTD_MAGIC:
                    return zstandard.ZstdDecompressor().decompress(a["raw"], max_output_size=max(a["usize"], 1 << 20))
                return a["raw"]
        raise KeyError(name)

    def rebuild(self, replacements: dict, level: int = 10) -> bytes:
        """New archive bytes with the named assets replaced by the given uncompressed data."""
        names = {a["name"] for a in self.assets}
        missing = set(replacements) - names
        if missing:
            raise ValueError(f"archive has no asset(s): {sorted(missing)[:3]}")
        out = bytearray(self.data[:self.first])
        cctx = zstandard.ZstdCompressor(level=level)
        started = False
        for a in sorted(self.assets, key=lambda a: a["offset"]):
            if a["name"] in replacements:
                data = replacements[a["name"]]
                raw = cctx.compress(data) if a["raw"][:4] == ZSTD_MAGIC else data
                usize = len(data)
            else:
                raw, usize = a["raw"], a["usize"]
            if started:
                out.append(0)  # every blob is followed by a NUL, then 16-byte aligned
            while len(out) % 16:
                out.append(0)
            off = len(out)
            out += raw
            started = True
            struct.pack_into("<I", out, a["pos"] + 0x14, len(raw))
            struct.pack_into("<I", out, a["pos"] + 0x18, usize)
            struct.pack_into("<Q", out, a["offpos"], off)
        out.append(0)
        return bytes(out)
