"""Rebuild the board artwork archives, changing only the affected texture blocks."""
import argparse
from collections import Counter
from pathlib import Path
import re

import etcpak
import numpy as np
from PIL import Image

from bea import Bea
from bntx import swz
from bntxm import textures
from board_art import board, versus
from sarc import Sarc


ARCHIVES = {
    "hs_system": 25,
    "hsbd00": 3,
    "hsbd01": 2,
    "hsbd02": 2,
    "hsbd03": 2,
    "hsbd04": 2,
    "hsbd05": 2,
    "hsmn02": 6,
    "hsmn06": 10,
    "hsmn08": 10,
}
BOARD = re.compile(r"(?:(?:sys|hsmn02|hsmn06)_name_hsbd(0[1-5])|hsbd(0[1-5])_title_00)\^[qu]")
VS = {"hsbd00_icon_result_13", "hsbd00_mass_08", "hsbd00_wipe_03", "hsbd_map_mass_08", "hsmn02_mass_b_03"}


def replace_texture(output, texture, before, after):
    """Keep the BNTX metadata, mip offsets, and every unchanged BC block intact."""
    if texture.layers != 1 or texture.mips != 1 or texture.tile == 1 or texture.f[0] not in ("BC3", "BC7"):
        raise ValueError(f"Unsupported board texture: {texture.name}")
    w, h, wb, hb, bpp, bhl = texture.layout()
    if before.shape != after.shape or after.shape != (h, w, 4):
        raise ValueError(f"Dimensions changed: {texture.name}")
    if not after[..., 3].any():
        raise ValueError(f"Empty board texture: {texture.name}")

    diff = np.any(before != after, axis=2)
    padding = ((0, hb * 4 - h), (0, wb * 4 - w))
    blocks = np.pad(diff, padding).reshape(hb, 4, wb, 4).any(axis=(1, 3))
    if not blocks.any():
        raise ValueError(f"Board texture was not changed: {texture.name}")
    pixels = np.pad(after, padding + ((0, 0),), mode="edge")
    width, height = wb * 4, hb * 4
    if texture.f[0] == "BC3":
        encoded = etcpak.compress_bc3(pixels.tobytes(), width, height)
    else:
        encoded = etcpak.compress_bc7(pixels.tobytes(), width, height, None)
    offsets = swz(wb, hb, bpp, bhl) + texture.mipo[0]
    if offsets.max() + bpp > texture.mipo[0] + texture.mip_size(0):
        raise ValueError(f"Invalid swizzle bounds: {texture.name}")
    source = np.frombuffer(encoded, dtype=np.uint8).reshape(hb, wb, bpp)
    destination = np.frombuffer(output, dtype=np.uint8)
    indices = offsets[blocks, None] + np.arange(bpp)
    destination[indices] = source[blocks]


def rebuild_container(data, preview, counts):
    if data.startswith(b"SARC"):
        archive = Sarc(data)
        output = bytearray(data)
        for node, name in zip(archive.nodes, archive.order):
            start, end = (archive.data_off + off for off in node[2:])
            changed = rebuild_container(archive.files[name], preview, counts)
            if changed is not None:
                assert len(changed) == end - start
                output[start:end] = changed
        return bytes(output) if output != data else None

    if not data.startswith(b"BNTX"):
        return None
    output = None
    for texture in textures(data):
        name = texture.name
        match = BOARD.fullmatch(name)
        if not match and name.split("^", 1)[0] not in VS:
            continue
        before = texture.decode(data)
        image = Image.fromarray(before.copy())
        if match:
            image = board(image, match[1] or match[2])
        else:
            image = versus(image, wipe=name.startswith("hsbd00_wipe_03^"))
        if output is None:
            output = bytearray(data)
        replace_texture(output, texture, before, np.asarray(image))
        counts[name] += 1
        if preview is not None and counts[name] == 1:
            Image.fromarray(texture.decode(output)).save(preview / f"{name}.png")
    return bytes(output) if output is not None else None


def build_ui(source=Path("work/rom/Archive"), output=Path("dist/iTzFaisal-Arabic/romfs/Archive"), preview=None):
    output.mkdir(parents=True, exist_ok=True)
    if preview is not None:
        preview.mkdir(parents=True, exist_ok=True)
    for name, expected in ARCHIVES.items():
        filename = f"{name}.nx.bea"
        archive = Bea(source / filename)
        counts = Counter()
        replacements = {}
        for asset in archive.assets:
            if asset.name.endswith(".lyt"):
                data = rebuild_container(asset.data(), preview, counts)
                if data is not None:
                    replacements[asset.name] = data
        total = sum(counts.values())
        if total != expected:
            raise ValueError(f"{filename}: found {total} board/VS textures, expected {expected}")
        archive.save(output / filename, replacements, level=10)
        print(f"{filename}: {total} textures")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", type=Path, help="save decoded output PNGs in this directory")
    args = parser.parse_args()
    build_ui(preview=args.preview)
