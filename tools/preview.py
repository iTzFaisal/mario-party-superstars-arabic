"""Preview Arabic through the game's rebuilt bitmap fonts."""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

from build_mod import to_visual
from ffnt import Ffnt
from markup import PH_RE, TOKEN_RE


def render(text, size):
    paths = [
        Path(f"work/x/Parts.lyt/Parts.lyt/Font/hsfont_{size}_extension.bffnt"),
        Path(f"work/out_fonts/hsfont_{size}_newrodin.bffnt"),
        Path(f"work/x/Parts_jpuseu.lyt/Parts.lyt/Font/hsfont_{size}_rodinntlg.bffnt"),
    ]
    fonts = [Ffnt(path.read_bytes()) for path in paths]
    cells = {}
    for font in fonts:
        for code, (cell, widths) in font.cells().items():
            cells.setdefault(code, (cell, widths, font.tglp.baseline))

    text = to_visual(text, text)
    text = TOKEN_RE.sub(
        lambda m: chr(int(m[2], 16)) if m[1] == "i" else m[2].split("|")[-1] if m[1] == "p" else "",
        text,
    )
    lines = PH_RE.sub("0", text).split("\n")
    fallback = cells[ord("?")]
    ink = []
    right = bottom = 0
    for row, line in enumerate(lines):
        pen = 24
        baseline = 24 + fonts[1].finf.ascent + fonts[1].finf.line_feed * row
        for char in line:
            cell, (bearing, width, advance), cell_baseline = cells.get(ord(char), fallback)
            x, y = pen + bearing, baseline - cell_baseline
            if char != " " and width:
                ink.append((x, y, cell[:, :width]))
            right = max(right, x + width)
            bottom = max(bottom, y + cell.shape[0])
            pen += advance
    canvas = np.zeros((max(bottom, 48) + 24, max(right, 48) + 24), dtype=np.uint8)
    for x, y, cell in ink:
        region = canvas[y:y + cell.shape[0], x:x + cell.shape[1]]
        np.maximum(region, cell, out=region)
    return Image.fromarray(255 - canvas)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("size", choices=("small", "middle", "large"))
    parser.add_argument("text")
    args = parser.parse_args()
    render(args.text, args.size).save(args.output)
