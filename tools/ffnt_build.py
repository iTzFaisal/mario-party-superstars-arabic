"""Write FFNT fonts: re-pack the original glyph cells plus new glyphs into BC4 sheets (texture array layers)."""
import struct

import numpy as np

from bntx import swz


def bc4_encode(img: np.ndarray) -> bytes:
    """img uint8 [H, W] (multiple of 4) -> BC4 blocks in linear (row-major block) order"""
    H, W = img.shape
    b = img.reshape(H // 4, 4, W // 4, 4).transpose(0, 2, 1, 3).reshape(-1, 16).astype(np.int32)
    hi = b.max(1)
    lo = b.min(1)
    # 8-level mode needs r0 > r1; flat blocks: r0 == r1 -> all index 0
    r0, r1 = hi, lo
    pal = np.stack([r0, r1] + [((7 - i) * r0 + i * r1 + 3) // 7 for i in range(1, 7)], 1)  # idx 0,1,2..7
    d = np.abs(b[:, :, None] - pal[:, None, :])
    idx = d.argmin(2).astype(np.uint64)
    flat = hi == lo
    idx[flat] = 0
    bits = np.zeros(len(b), np.uint64)
    for i in range(16):
        bits |= idx[:, i] << np.uint64(3 * i)
    out = np.zeros((len(b), 8), np.uint8)
    out[:, 0] = r0
    out[:, 1] = r1
    for i in range(6):
        out[:, 2 + i] = ((bits >> np.uint64(8 * i)) & np.uint64(0xFF)).astype(np.uint8)
    return out.tobytes()


def swizzle(linear: bytes, wb, hb, bpp, bhl, size) -> bytes:
    off = swz(wb, hb, bpp, bhl)
    out = np.zeros(size, np.uint8)
    lin = np.frombuffer(linear, np.uint8).reshape(hb, wb, bpp)
    out[(off[..., None] + np.arange(bpp)).reshape(-1)] = lin.reshape(-1)
    return out.tobytes()


def bc7_encode(img: np.ndarray) -> bytes:
    """img uint8 RGBA [H, W, 4] -> BC7 blocks in linear order (etcpak)"""
    import etcpak
    H, W = img.shape[:2]
    return etcpak.compress_bc7(np.ascontiguousarray(img).tobytes(), W, H, None)


def build_bntx(template: bytes, tex, layers_img, fmt=12):
    """template: original BNTX bytes; tex: bntx.Tex parsed at offset 0 of template; layers_img: list of upright
    uint8 images ([h,w] for BC4 fmt 12, [h,w,4] RGBA for BC7 fmt 18/19)."""
    h, w = layers_img[0].shape[:2]
    assert (w, h) == (tex.w, tex.h)
    wb, hb_ = w // 4, h // 4
    bhl = tex.tl & 7
    while bhl > 0 and hb_ <= (8 << bhl) // 2:
        bhl -= 1
    layer_size = tex.size // tex.layers
    if fmt in (18, 19):
        data = b"".join(swizzle(bc7_encode(img[::-1]), wb, hb_, 16, bhl, layer_size) for img in layers_img)
    else:
        data = b"".join(swizzle(bc4_encode(img[::-1]), wb, hb_, 8, bhl, layer_size) for img in layers_img)
    n = len(layers_img)
    t = bytearray(template)
    data_start = tex.mipo[0]  # absolute in template (template starts at BNTX)
    old_rlt = struct.unpack_from("<I", t, 0x18)[0]
    head = t[:data_start]
    rlt = t[old_rlt:]
    out = bytearray(head) + data
    new_rlt = len(out)
    out += rlt
    struct.pack_into("<I", out, 0x18, new_rlt)
    struct.pack_into("<I", out, 0x1C, len(out))
    bi = tex.bi
    struct.pack_into("<i", out, bi + 0x30, n)
    struct.pack_into("<I", out, bi + 0x50, len(data))
    brtd = data_start - 0x10
    assert out[brtd:brtd + 4] == b"BRTD"
    struct.pack_into("<Q", out, brtd + 8, 0x10 + len(data))
    # relocation table: self offset + data section size
    assert out[new_rlt:new_rlt + 4] == b"_RLT"
    struct.pack_into("<I", out, new_rlt + 4, new_rlt)
    nsec = struct.unpack_from("<I", out, new_rlt + 8)[0]
    for i in range(nsec):
        so = new_rlt + 0x10 + 0x18 * i
        off, size = struct.unpack_from("<II", out, so + 8)
        if off == brtd:
            struct.pack_into("<I", out, so + 12, 0x10 + len(data))
    return bytes(out)


def build_ffnt(orig, glyphs, cell_w, cell_h, baseline, max_char_w=None):
    """orig: Ffnt (template).  glyphs: list of (code, img uint8 [cell_h, cell_w], (left, glyph_w, char_w)) in glyph-index order.
    Returns new FFNT bytes."""
    t = orig.tglp
    sw, sh = t.sheet_w, t.sheet_h
    cols = sw // (cell_w + 1)
    rows = sh // (cell_h + 1)
    per = cols * rows
    nsheets = (len(glyphs) + per - 1) // per
    shape = (sh, sw, 4) if t.fmt in (18, 19) else (sh, sw)
    sheets = [np.zeros(shape, np.uint8) for _ in range(nsheets)]
    for gi, (code, img, _) in enumerate(glyphs):
        s, r = divmod(gi, per)
        row, col = divmod(r, cols)
        x = col * (cell_w + 1) + 1
        y = row * (cell_h + 1) + 1
        sheets[s][y:y + cell_h, x:x + cell_w] = img
    d = orig.data
    tex = orig.tex
    bntx_start = t.data_off
    old_bntx_size = struct.unpack_from("<I", d, bntx_start + 0x1C)[0]
    template = d[bntx_start:bntx_start + old_bntx_size]
    from bntx import Tex

    ttex = Tex(template, 0)
    bntx = build_bntx(template, ttex, sheets, t.fmt)

    out = bytearray(d[:0x14])  # FFNT header
    finf = bytearray(d[0x14:0x34])
    out += finf
    tglp_pos = len(out)
    tglp = bytearray(b"TGLP" + b"\0" * 4)
    tglp += struct.pack("<BBBBIHHHHHHI", cell_w, cell_h, nsheets, max_char_w or t.max_char_w, len(bntx) // nsheets,
                        baseline, t.fmt, cols, rows, sw, sh, bntx_start)
    out += tglp
    out += b"\0" * (bntx_start - len(out))
    out += bntx
    while len(out) % 4:
        out.append(0)
    struct.pack_into("<I", out, tglp_pos + 4, len(out) - tglp_pos)
    # CWDH (single block)
    cw_pos = len(out)
    cw = bytearray(b"CWDH\0\0\0\0" + struct.pack("<HHI", 0, len(glyphs) - 1, 0))
    for _, _, (l, gw, chw) in glyphs:
        cw += struct.pack("<bBB", l, gw, chw)
    while len(cw) % 4:
        cw.append(0)
    struct.pack_into("<I", cw, 4, len(cw))
    out += cw
    # CMAP: one scan block with every code (sorted)
    cm_pos = len(out)
    codes = sorted((c, gi) for gi, (cl, _, _) in enumerate(glyphs) for c in (cl if isinstance(cl, (list, tuple)) else [cl]))
    cm = bytearray(b"CMAP\0\0\0\0" + struct.pack("<IIHHI", 0, 0xFFFF, 2, 0, 0))
    cm += struct.pack("<I", len(codes))
    for code, gi in codes:
        cm += struct.pack("<IHH", code, gi, 0)
    struct.pack_into("<I", cm, 4, len(cm))
    out += cm
    # header + FINF pointers
    struct.pack_into("<I", out, 0x0C, len(out))
    struct.pack_into("<H", out, 0x10, 4)  # FINF TGLP CWDH CMAP
    struct.pack_into("<III", out, 0x14 + 0x14, tglp_pos + 8, cw_pos + 8, cm_pos + 8)
    return bytes(out)
