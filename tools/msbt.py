"""MSBT (MsgStdBn) reader / writer that preserves everything except TXT2 strings.

Strings are exposed as python str where control tags are encoded as
  {{tag:GROUP:TYPE:HEXPARAMS}}   (0x0E tags)
  {{end:GROUP:TYPE}}             (0x0F closing tags)
"""
import re
import struct


class Msbt:
    def __init__(self, data: bytes):
        self.data = bytes(data)
        d = self.data
        assert d[:8] == b"MsgStdBn", d[:8]
        assert d[8:10] == b"\xff\xfe"  # little endian only
        self.encoding = d[0x0C]
        assert self.encoding == 1, "only UTF-16 supported"
        nsec = struct.unpack_from("<H", d, 0x0E)[0]
        self.sections = []  # (magic, raw_body)
        pos = 0x20
        for _ in range(nsec):
            magic = d[pos:pos + 4]
            size = struct.unpack_from("<I", d, pos + 4)[0]
            body = d[pos + 0x10: pos + 0x10 + size]
            self.sections.append([magic, body])
            pos += 0x10 + size
            pos = (pos + 15) & ~15
        self.labels = self._parse_labels()
        self.strings = self._parse_txt2()

    def _sec(self, magic):
        for m, b in self.sections:
            if m == magic:
                return b
        return None

    def _parse_labels(self):
        b = self._sec(b"LBL1")
        labels = {}
        if b is None:
            return labels
        n = struct.unpack_from("<I", b, 0)[0]
        for i in range(n):
            cnt, off = struct.unpack_from("<II", b, 4 + i * 8)
            p = off
            for _ in range(cnt):
                ln = b[p]
                name = b[p + 1: p + 1 + ln].decode("ascii")
                idx = struct.unpack_from("<I", b, p + 1 + ln)[0]
                labels[idx] = name
                p += 1 + ln + 4
        return labels

    def _parse_txt2(self):
        b = self._sec(b"TXT2")
        n = struct.unpack_from("<I", b, 0)[0]
        offs = [struct.unpack_from("<I", b, 4 + 4 * i)[0] for i in range(n)] + [len(b)]
        out = []
        for i in range(n):
            out.append(decode(b[offs[i]:offs[i + 1]]))
        return out

    def items(self):
        for i, s in enumerate(self.strings):
            yield self.labels.get(i, f"#{i}"), s

    def build(self, strings=None) -> bytes:
        strings = self.strings if strings is None else strings
        enc = [encode(s) for s in strings]
        n = len(enc)
        body = bytearray(struct.pack("<I", n))
        off = 4 + 4 * n
        for e in enc:
            body += struct.pack("<I", off)
            off += len(e)
        for e in enc:
            body += e
        out = bytearray(self.data[:0x20])
        for m, b in self.sections:
            if m == b"TXT2":
                b = bytes(body)
            out += m + struct.pack("<I", len(b)) + b"\0" * 8 + b
            while len(out) % 16:
                out.append(0xAB)
        struct.pack_into("<I", out, 0x12, len(out))
        return bytes(out)


def decode(raw: bytes) -> str:
    s = []
    i = 0
    while i < len(raw):
        c = struct.unpack_from("<H", raw, i)[0]
        i += 2
        if c == 0x0E:
            g, t, sz = struct.unpack_from("<HHH", raw, i)
            i += 6
            p = raw[i:i + sz]
            i += sz
            s.append(f"{{{{tag:{g}:{t}:{p.hex()}}}}}")
        elif c == 0x0F:
            g, t = struct.unpack_from("<HH", raw, i)
            i += 4
            s.append(f"{{{{end:{g}:{t}}}}}")
        elif c == 0:
            if i != len(raw):
                s.append("{{nul}}")
        else:
            s.append(chr(c))
    # surrogate pairs come through as separate chars; join them
    return "".join(s).encode("utf-16-le", "surrogatepass").decode("utf-16-le")


TAG_RE = re.compile(r"\{\{(tag:(\d+):(\d+):([0-9a-f]*)|end:(\d+):(\d+)|nul)\}\}")


def encode(s: str) -> bytes:
    out = bytearray()
    pos = 0
    for m in TAG_RE.finditer(s):
        out += s[pos:m.start()].encode("utf-16-le")
        if m.group(1) == "nul":
            out += b"\0\0"
        elif m.group(2) is not None:
            p = bytes.fromhex(m.group(4))
            out += struct.pack("<HHHH", 0x0E, int(m.group(2)), int(m.group(3)), len(p)) + p
        else:
            out += struct.pack("<HHH", 0x0F, int(m.group(5)), int(m.group(6)))
        pos = m.end()
    out += s[pos:].encode("utf-16-le")
    out += b"\0\0"
    return bytes(out)
