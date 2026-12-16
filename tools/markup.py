"""Convert MSBT strings (msbt.py tag syntax) <-> translator-friendly markup (Mario Party Superstars).

  {{tag:0:3:X}}  -> {c:X}        text colour (RGBA hex); set ... reset pairs
  {{tag:0:2:X}}  -> {s:X}        text size (percent, u16 LE hex: 6400 = 100%)
  {{tag:0:1:X}}  -> {f:X}        font switch (ffff = back)
  {{tag:1:1:X}}  -> {p:a|b}      singular|plural word chosen from the preceding number; param = u16 byte length +
                                 UTF-16 "a, b" (the separator is ", " or "," - kept per string)
  {{tag:1:6:X}}  -> {w:X}        dialogue pacing / wait (0000, 0100, 0c00, 1e00)
  other tags     -> {t:G:T:X}, {t:end:G:T}, {t:nul}
  U+E000-U+F8FF  -> {i:e020}     icon glyph (buttons, coin, star...)
  [0] [1] ...    -> kept as is   runtime placeholders replaced by the game (names or numbers)
  \\r\\n           -> \\n
"""
import re
import struct

TOKEN_RE = re.compile(r"\{(c|s|f|t|i|p|w):([^{}]*)\}")
PH_RE = re.compile(r"\[\d\]")


def plural_split(param_hex: str):
    b = bytes.fromhex(param_hex)
    n = struct.unpack_from("<H", b, 0)[0]
    assert len(b) == 2 + n, param_hex
    s = b[2:].decode("utf-16-le")
    sep = ", " if ", " in s else ","
    return s.split(sep), sep


def plural_param(forms, sep=",") -> str:
    e = sep.join(forms).encode("utf-16-le")
    return (struct.pack("<H", len(e)) + e).hex()


def to_markup(s: str) -> str:
    def tag(m):
        if m.group(1) == "nul":
            return "{t:nul}"
        if m.group(2) is None:
            return "{t:end:%s:%s}" % (m.group(5), m.group(6))
        g, t, p = int(m.group(2)), int(m.group(3)), m.group(4)
        if g == 0 and t == 3:
            return "{c:%s}" % p
        if g == 0 and t == 2:
            return "{s:%s}" % p
        if g == 0 and t == 1:
            return "{f:%s}" % p
        if g == 1 and t == 1:
            forms, sep = plural_split(p)
            assert all("|" not in f and "{" not in f for f in forms)
            return "{p:%s}" % "|".join(forms)
        if g == 1 and t == 6:
            return "{w:%s}" % p
        return "{t:%d:%d:%s}" % (g, t, p)

    from msbt import TAG_RE

    s = TAG_RE.sub(tag, s)
    s = re.sub("[-]", lambda m: "{i:%04x}" % ord(m.group()), s)
    return s.replace("\r\n", "\n")


def from_markup(s: str, plural_conv=None, plural_sep=None) -> str:
    """markup -> msbt tag syntax. plural_conv(text) is applied to plural word forms (e.g. Arabic shaping).
    plural_sep: separator used when re-encoding plural forms (default: ', ' if the forms are Latin-only English
    and the caller passes it, else ',')."""
    def tok(m):
        k, v = m.group(1), m.group(2)
        if k == "c":
            return "{{tag:0:3:%s}}" % v
        if k == "s":
            return "{{tag:0:2:%s}}" % v
        if k == "f":
            return "{{tag:0:1:%s}}" % v
        if k == "w":
            return "{{tag:1:6:%s}}" % v
        if k == "i":
            return chr(int(v, 16))
        if k == "p":
            forms = v.split("|")
            if plural_conv:
                forms = [plural_conv(f) for f in forms]
            return "{{tag:1:1:%s}}" % plural_param(forms, plural_sep or ",")
        if k == "t":
            if v == "nul":
                return "{{nul}}"
            if v.startswith("end:"):
                _, g, t = v.split(":")
                return "{{end:%s:%s}}" % (g, t)
            g, t, p = v.split(":")
            return "{{tag:%s:%s:%s}}" % (g, t, p)
        raise ValueError(m.group())

    s = s.replace("\r\n", "\n").replace("\n", "\r\n")
    return TOKEN_RE.sub(tok, s)


def roundtrip_ok(raw: str) -> bool:
    """markup round trip; plural separators are restored from the original."""
    mk = to_markup(raw)
    seps = [plural_split(m.group(1))[1] for m in re.finditer(r"\{\{tag:1:1:([0-9a-f]*)\}\}", raw)]
    it = iter(seps)
    out = re.sub(r"\{p:[^{}]*\}", lambda m: from_markup(m.group(0), plural_sep=next(it)), mk)
    return from_markup(out) == raw


def tokens(s: str):
    """structural tokens of a markup string (plural contents excluded) + [N] placeholders"""
    out = [(m.group(1), "" if m.group(1) == "p" else m.group(2)) for m in TOKEN_RE.finditer(s)]
    out += [("ph", x) for x in PH_RE.findall(TOKEN_RE.sub("", s))]
    return out


def visible(s: str) -> str:
    """text as it appears: icons and placeholders count as one char"""
    s = TOKEN_RE.sub(lambda m: "#" if m.group(1) == "i" else (m.group(2).split("|")[-1] if m.group(1) == "p" else ""), s)
    return PH_RE.sub("#", s)
