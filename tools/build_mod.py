"""Build the Arabic mod -> dist/iTzFaisal-Arabic/romfs/Archive/*.bea

  uv run tools/build_mod.py [fonts] [text] [ui] [release]  (default: fonts text ui)

text : mess.nx.bea           USen + EUen msbt <- text/ar_*.json (+ text/fixups.json), shaped + visually reordered.
                             Every other language folder is kept byte-identical.
fonts: Parts_jpuseu.lyt.nx.bea  *_newrodin + hsfont_emote_01 <- work/out_fonts (tools/build_fonts.py)
       Parts.lyt.nx.bea        hsfont_mario + hsfont_mario_out (telop font) <- tools/build_mario_font.py
"""
import glob
import json
import os
import re
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

sys.path.insert(0, os.path.dirname(__file__))
from arabic_visual import convert  # noqa: E402
from bea import Bea  # noqa: E402
from build_fcpx import main as build_font_holder  # noqa: E402
from ffnt import Ffnt  # noqa: E402
from markup import PH_RE, TOKEN_RE, from_markup, to_markup  # noqa: E402
from msbt import Msbt  # noqa: E402
from build_mario_font import is_telop  # noqa: E402
from build_ui import build_ui  # noqa: E402

ROM = "work/rom/Archive/"
MOD = "dist/iTzFaisal-Arabic"
OUT = f"{MOD}/romfs/Archive/"
FONT_SRC = "work/x/Parts_jpuseu.lyt/Parts.lyt/Font/"
EXT_SRC = "work/x/Parts.lyt/Parts.lyt/Font/"
FONTS_BUILT = "work/out_fonts/"
FONT_FILES = ["hsfont_small_newrodin", "hsfont_middle_newrodin", "hsfont_large_newrodin", "hsfont_emote_01"]
LANGS = ("USen", "EUen")

# placeholder kind from the English context: number-like placeholders stay LTR (EN), names are RTL objects
NUM_AFTER = re.compile(r"(\{[ip]:|[./:\-+?\d\[]|yd|pts|points?\b|wins?\b|turns?\b|songs?\b|hours?\b|mins?\b|rounds?\b"
                       r"|left\b|away\b|place\b|rank\b|cleared\b|coins?\b|-)", re.I)
NAME_CTX = [re.compile(p) for p in (r"Your turn, \[\d\]", r"\[\d\]'s Room", r"Waiting for \[\d\] to start",
                                    r"character,\n\[\d\]")]
STRIP = re.compile(r"^(?:\s|\{[cs]:[0-9a-f]+\})*")


def ph_kinds(en):
    """{'[0]': 'n'|'v1'} for each placeholder of an English markup string"""
    out = {}
    for m in PH_RE.finditer(en):
        after = STRIP.sub("", en[m.end():])
        before = en[:m.start()]
        if NUM_AFTER.match(after):
            k = "n"
        elif before.endswith("{c:ff3502ff}") or any(p.search(en) and m.group() in p.search(en).group() for p in NAME_CTX):
            k = "v1"
        else:
            k = "n"
        out[m.group()] = k
    return out


def to_visual(ar, en):
    """logical Arabic markup -> visual markup (placeholders protected as tokens during the conversion)"""
    kinds = ph_kinds(en)
    s = PH_RE.sub(lambda m: "{%s:%s}" % (kinds.get(m.group(), "n"), m.group()[1]), ar)
    v = convert(s, number_keys=("n",), word_keys=("v1", "p"))
    return re.sub(r"\{(?:n|v1):(\d)\}", r"[\1]", v)


def load_translations():
    en = json.load(open("text/en.json", encoding="utf-8"))
    ar = {}
    for p in sorted(glob.glob("text/ar_*.json")):
        ar.update(json.load(open(p, encoding="utf-8")))
    fix = {}
    if os.path.exists("text/fixups.json"):
        fix = json.load(open("text/fixups.json", encoding="utf-8"))
    by_ref = {}  # "file/label" or "EU:file/label" -> (en markup, ar markup or None)
    for k, v in en.items():
        a = fix.get(k, ar.get(k))
        for r in v["refs"]:
            by_ref[r] = (v["en"], a)
    return by_ref, fix.get("_replace", [])


def font_chars():
    """characters available in the small font chain (built newrodin + rodinntlg + extension)"""
    chars = set()
    for p in (FONTS_BUILT + "hsfont_small_newrodin.bffnt", FONT_SRC + "hsfont_small_rodinntlg.bffnt",
              EXT_SRC + "hsfont_small_extension.bffnt"):
        chars |= set(Ffnt(open(p, "rb").read()).cmap)
    return chars


def build_text():
    by_ref, repl = load_translations()
    avail = font_chars()
    missing_chars = {}
    stats = {"translated": 0, "untranslated": 0, "kept (no letters/test)": 0}
    untranslated = []
    b = Bea(f"{ROM}mess.nx.bea")
    reps = {}
    for a in b.assets:
        lang = a.name.split("/")[2] if a.name.count("/") >= 3 else ""
        if lang not in LANGS or not a.name.endswith(".msbt"):
            continue
        fname = os.path.basename(a.name)[:-5]
        m = Msbt(a.data())
        out = []
        for lab, s in m.items():
            ref = f"{fname}/{lab}"
            t = (by_ref.get(f"EU:{ref}") if lang == "EUen" else None) or by_ref.get(ref)
            if lang == "EUen" and f"EU:{ref}" not in by_ref and t is not None and to_markup(s) != t[0]:
                t = None  # EU text differs but has no EU entry (no letters): keep the EU original
            if t is None or t[1] is None:
                out.append(s)
                if lang == "USen":
                    if t is None:
                        stats["kept (no letters/test)"] += 1
                    else:
                        stats["untranslated"] += 1
                        untranslated.append(ref)
                continue
            ar = t[1]
            for old, new in repl:
                ar = ar.replace(old, new)
            vis = to_visual(ar, t[0])
            if is_telop(ref):
                vis = vis.replace("!", "ǃ")  # raised "!" in the telop font (see build_mario_font.py)
            ms = from_markup(vis, plural_sep=",")
            for ch in set(TOKEN_RE.sub("", vis)):
                if ord(ch) not in avail and ch not in "\n\r":
                    missing_chars.setdefault(ch, ref)
            out.append(ms)
            if lang == "USen":
                stats["translated"] += 1
        reps[a.name] = m.build(out)
    os.makedirs(OUT, exist_ok=True)
    b.save(f"{OUT}mess.nx.bea", reps)
    print("text:", stats)
    if untranslated:
        print("  untranslated e.g.", untranslated[:10])
    if missing_chars:
        print("WARNING characters missing from fonts:",
              {f"U+{ord(c):04X} {c}": r for c, r in list(missing_chars.items())[:40]})


def build_fonts():
    b = Bea(f"{ROM}Parts.lyt.nx.bea")
    reps = {f"Parts.lyt/Font/{n}.bffnt": open(f"{FONTS_BUILT}{n}.bffnt", "rb").read()
            for n in ("hsfont_mario", "hsfont_mario_out")}
    os.makedirs(OUT, exist_ok=True)
    b.save(f"{OUT}Parts.lyt.nx.bea", reps, level=10)
    print("fonts: Parts.lyt.nx.bea written (telop font)")
    b = Bea(f"{ROM}Parts_jpuseu.lyt.nx.bea")
    reps = {f"Parts.lyt/Font/{n}.bffnt": open(f"{FONTS_BUILT}{n}.bffnt", "rb").read() for n in FONT_FILES}
    names = {a.name for a in b.assets}
    assert set(reps) <= names, set(reps) - names
    os.makedirs(OUT, exist_ok=True)
    b.save(f"{OUT}Parts_jpuseu.lyt.nx.bea", reps, level=10)
    print("fonts: Parts_jpuseu.lyt.nx.bea written")
    build_font_holder()


def release():
    # The rebuilt archives contain other languages and original art. Ship the
    # installer and translation sources; build those archives on the player's PC.
    root = Path(__file__).resolve().parents[1]
    name = "iTzFaisal-Arabic-Superstars-1.1.1"
    zp = root / "dist" / f"{name}.zip"
    zp.parent.mkdir(exist_ok=True)
    sources = (
        "README.md", "LICENSE", ".python-version", "pyproject.toml", "uv.lock",
        "fonts/*.ttf", "fonts/*-OFL.txt", "text/ar_[0-9][0-9].json",
        "text/fixups.json", "text/GUIDE.md", "text/glossary_names.json",
        "tools/*.py", "tools/romfs-1.1.1.json",
    )
    paths = []
    for pattern in sources:
        matches = sorted(root.glob(pattern))
        if not matches:
            raise FileNotFoundError(pattern)
        paths.extend(matches)
    with ZipFile(zp, "w", compression=ZIP_DEFLATED) as archive:
        for path in paths:
            archive.write(path, f"{name}/{path.relative_to(root).as_posix()}")
    print("release:", zp)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    steps = sys.argv[1:] or ["fonts", "text", "ui"]
    if "fonts" in steps:
        build_fonts()
    if "text" in steps:
        build_text()
    if "ui" in steps:
        build_ui()
    if "release" in steps:
        release()
