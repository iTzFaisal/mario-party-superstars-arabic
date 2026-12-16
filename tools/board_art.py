"""Redraw the five board titles and VS graphics in their original texture bounds."""
from functools import lru_cache

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFilter
from scipy import ndimage

from glyph_render import Renderer


# Coordinates refer to a 512×256 board-logo canvas. The art is shared by the
# selection, records, retry and board-intro layouts at different resolutions.
BOARDS = {
    "01": (
        [(58, 52), (156, 35), (182, 57), (270, 51), (378, 44), (404, 59),
         (416, 108), (399, 141), (359, 147), (366, 184), (334, 199),
         (222, 214), (191, 198), (181, 154), (128, 166), (95, 159),
         (85, 123), (60, 84)],
        ("#fff4c4", "#ffc7de", "#a93465"), ("#ff88b9", "#ec488f", "#661b40"),
        [("كعكة عيد ميلاد", (109, 71, 390, 130)), ("بيتش", (157, 135, 347, 195))],
    ),
    "02": (
        [(44, 82), (455, 78), (474, 95), (474, 160), (461, 174),
         (268, 166), (51, 178), (38, 160), (38, 101)],
        ("#303378", "#110a3b", "#b5eaff"), ("#f0faff", "#32d9ff", "#1704b1"),
        [("أرض الفضاء", (62, 89, 451, 165))],
    ),
    "03": (
        [(83, 124), (433, 124), (433, 179), (418, 193), (301, 194),
         (264, 210), (227, 204), (193, 193), (93, 191), (83, 177)],
        ("#f7d181", "#ce9341", "#986121"), ("#633414", "#3d1c0c", "#ffe4ae"),
        [("غابة وودي", (91, 126, 423, 182))],
    ),
    "04": (
        [(58, 103), (157, 74), (177, 89), (176, 103), (297, 91),
         (344, 76), (371, 105), (367, 135), (413, 135), (445, 108),
         (466, 111), (475, 131), (478, 174), (463, 195), (369, 200),
         (346, 223), (292, 222), (266, 197), (166, 207), (123, 218),
         (105, 192), (119, 163), (77, 149)],
        ("#fff6ad", "#ffbb28", "#f17231"), ("#fff157", "#ffd123", "#e34819"),
        [("جزيرة يوشي", (110, 100, 375, 151)), ("الاستوائية", (185, 151, 455, 208))],
    ),
    "05": (
        [(153, 75), (203, 75), (214, 92), (266, 78), (314, 82), (373, 94),
         (380, 112), (430, 106), (454, 119), (462, 147), (450, 183),
         (424, 217), (361, 220), (290, 215), (275, 188), (197, 195),
         (152, 193), (141, 167), (144, 119)],
        ("#3c225e", "#160d28", "#170e18"), ("#ff6624", "#ffc14e", "#100914"),
        [("أرض الرعب", (156, 99, 449, 198))],
    ),
}


@lru_cache(maxsize=64)
def letter_mask(text, w, h):
    """HarfBuzz-shaped Arabic, cropped to ink and fitted without stretching."""
    renderer = Renderer("fonts/Lalezar-Regular.ttf", 150)
    coverage, *_ = renderer.render_line(text)
    mask = Image.fromarray(np.round(coverage.clip(0, 1) * 255).astype("uint8"))
    mask = mask.crop(mask.getbbox())
    scale = min(w / mask.width, h / mask.height)
    return mask.resize((round(mask.width * scale), round(mask.height * scale)), Image.Resampling.LANCZOS)


def paint(canvas, mask, colors, stroke, top, bottom, texture=0):
    """Paint an outlined mask with a vertical gradient and optional fine grain."""
    if stroke:
        outline = mask.filter(ImageFilter.MaxFilter(2 * stroke + 1))
        canvas.paste(colors[2], (0, 0, *canvas.size), outline)
    y = np.arange(canvas.height, dtype=np.float32)[:, None]
    phase = np.clip((y - top) / max(1, bottom - top), 0, 1)
    rgb = np.asarray(ImageColor.getrgb(colors[0])) * (1 - phase) + np.asarray(ImageColor.getrgb(colors[1])) * phase
    rgb = np.broadcast_to(rgb[:, None, :], (canvas.height, canvas.width, 3)).copy()
    if texture:
        x = np.arange(canvas.width)[None, :]
        rgb += (np.sin(y * 0.79 + np.sin(x * 0.046)) * texture)[..., None]
    canvas.paste(Image.fromarray(rgb.clip(0, 255).astype("uint8")), (0, 0), mask)


def lettering(canvas, reference, text, box, colors, stroke):
    sx, sy = canvas.width / reference[0], canvas.height / reference[1]
    x0, y0, x1, y1 = (round(a * s) for a, s in zip(box, (sx, sy, sx, sy)))
    glyphs = letter_mask(text, x1 - x0, y1 - y0)
    x = (x0 + x1 - glyphs.width) // 2
    y = (y0 + y1 - glyphs.height) // 2
    mask = Image.new("L", canvas.size)
    mask.paste(glyphs, (x, y))
    paint(canvas, mask, colors, max(1, round(stroke * sx)), y, y + glyphs.height)


def board(image, number):
    """Retouch the lettering area while keeping the surrounding illustration."""
    polygon, panel_colors, ink, lines = BOARDS[number]
    w, h = image.size
    panel = Image.new("L", (w * 2, h * 2))
    ImageDraw.Draw(panel).polygon([(round(x * w / 256), round(y * h / 128)) for x, y in polygon], fill=255)
    panel = panel.resize(image.size, Image.Resampling.LANCZOS)
    paint(image, panel, panel_colors, max(1, round(w / 128)), h * 0.2, h * 0.85, texture=6 if number == "03" else 2)
    for text, box in lines:
        lettering(image, (512, 256), text, box, ink, stroke=5 if number == "05" else 3)
    return image


def versus(image, wipe=False):
    """Replace the VS lettering, keeping the blue tile and its original alpha."""
    ink = ("#fff352", "#ffc400", "#984009")
    if wipe:
        # The wipe is only lettering on a transparent texture.
        bounds = image.getchannel("A").getbbox()
        canvas = Image.new("RGBA", image.size)
        lettering(canvas, image.size, "ضد", bounds, ink, stroke=4)
        return canvas
    # The visible lettering and border are yellow/orange or dark red. Extend
    # this mask slightly to cover block-compression ringing, then borrow from
    # the adjacent blue checkerboard while leaving the tile silhouette intact.
    rgba = np.asarray(image).copy()
    y, x = np.ogrid[:image.height, :image.width]
    rgb = rgba[..., :3].astype(int)
    warm = (rgb[..., 0] + 12 > rgb[..., 2]) & ((rgb[..., 0] - rgb[..., 2] > 30) | (rgb.max(axis=2) < 135))
    dx, dy = x / image.width - 0.5, y / image.height - 0.5
    area = (abs(dx) < 0.37) & (abs(dy) < 0.27)
    mask = ndimage.binary_dilation(warm & area, iterations=max(1, image.width // 70))
    mask &= dx**2 + dy**2 < 0.41**2
    blue = (rgba[..., 2].astype(int) - rgba[..., 0] > 90) & (rgba[..., 3] > 240)
    source = ndimage.distance_transform_edt(mask | ~blue, return_distances=False, return_indices=True)
    rgba[mask, :3] = rgba[source[0][mask], source[1][mask], :3]
    canvas = Image.fromarray(rgba)
    lettering(canvas, (100, 100), "ضد", (19, 33, 81, 66), ink, stroke=2)
    return canvas
