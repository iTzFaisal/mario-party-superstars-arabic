"""Give the system-font text panes (player / CPU / character names) Arabic glyphs -> dist .../font_holder.nx.bea

80 layouts draw names with fcpx "nintendo_udsg-r_std_003" (the console's scalable system fonts), which have no
Arabic, so Arabic names showed as "?". That chain lives in Archive/font_holder.nx.bea -> fonts/holder_layout.lyt
(SARC) -> fcpx/nintendo_udsg-r_std_003.bfcpx. It is rewritten as
    Pair( <our Arabic bitmap font>, <original multi-scalable system font node> )
so Arabic (and Latin) come from the bitmap font and everything else still falls back to the system fonts.

bfcpx layout (FCPX v9.3): header 0x14 + u32 1 + u32 4 (root at 0x18). Nodes: u32 type; type 2 = pair
(+4 first child offset, +8 second child offset, relative to the pair node); type 0 = bitmap font
(+4 name offset rel. to node, +8 0, +0xC name offset); type 1 = multi scalable font (offsets relative to its node).
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(__file__))
from bea import Bea  # noqa: E402
from sarc import Sarc  # noqa: E402

ROM = "work/rom/Archive/"
OUT = "dist/iTzFaisal-Arabic/romfs/Archive/"
TARGET = "fcpx/nintendo_udsg-r_std_003.bfcpx"
BITMAP = os.environ.get("SYSFONT_BITMAP", "hsfont_small_newrodin.bffnt")


def pair_with_bitmap(d: bytes, bitmap: str) -> bytes:
    assert d[:4] == b"FCPX" and struct.unpack_from("<I", d, 0x14)[0] == 4
    root = d[0x18:]
    name = bitmap.encode() + b"\0"
    name += b"\0" * (-len(name) % 4)
    bm = struct.pack("<IIII", 0, 0x10, 0, 0x10) + name
    first = 0x0C
    second = first + len(bm)
    body = struct.pack("<III", 2, first, second) + bm + root
    out = bytearray(d[:0x18]) + body
    struct.pack_into("<I", out, 0x0C, len(out))
    return bytes(out)


def main():
    b = Bea(f"{ROM}font_holder.nx.bea")
    a = b.get("fonts/holder_layout.lyt")
    s = Sarc(a.data())
    new = pair_with_bitmap(s.files[TARGET], BITMAP)
    lyt = s.build({TARGET: new})
    os.makedirs(OUT, exist_ok=True)
    b.save(f"{OUT}font_holder.nx.bea", {"fonts/holder_layout.lyt": lyt})
    print(f"font_holder.nx.bea: system font chain = Pair({BITMAP}, system fonts)")


if __name__ == "__main__":
    main()
