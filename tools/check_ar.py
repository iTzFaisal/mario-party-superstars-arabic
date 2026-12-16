"""check_ar.py text/ar_NN.json [...]  - validate translations against their chunk (same NN).

Reports: missing/extra ids, token mismatches, too many lines, too-long lines, Latin leftovers.
Exit code 1 if any hard error (tokens / ids / lines).
"""
import json
import os
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(__file__))
from markup import TOKEN_RE, tokens, visible  # noqa: E402

MIN_LINE = 16
SLACK = 1.10  # Arabic lines may be up to 10% longer than the longest English line


def check(ar_path, quiet=False):
    n = re.search(r"(\d+)\.json$", ar_path).group(1)
    en = json.load(open(f"text/chunk_{n}.json", encoding="utf-8"))
    ar = json.load(open(ar_path, encoding="utf-8"))
    hard, soft = [], []
    for k in en:
        if k not in ar:
            hard.append(f"{k}: missing")
    for k in ar:
        if k not in en:
            hard.append(f"{k}: unknown id")
    for k, e in en.items():
        a = ar.get(k)
        if a is None:
            continue
        if not isinstance(a, str):
            hard.append(f"{k}: not a string")
            continue
        if Counter(tokens(e)) != Counter(tokens(a)):
            hard.append(f"{k}: tokens differ\n    en: {tokens(e)}\n    ar: {tokens(a)}")
        # plural forms count
        pe = [m.group(2).count("|") for m in TOKEN_RE.finditer(e) if m.group(1) == "p"]
        pa = [m.group(2).count("|") for m in TOKEN_RE.finditer(a) if m.group(1) == "p"]
        if pe != pa:
            hard.append(f"{k}: plural forms differ {pe} vs {pa}")
        # colour order must be kept
        ce = [v for t, v in tokens(e) if t in ("c", "s", "f")]
        ca = [v for t, v in tokens(a) if t in ("c", "s", "f")]
        if Counter(ce) == Counter(ca) and ce != ca:
            hard.append(f"{k}: order of c/s/f tokens changed {ce} vs {ca}")
        if re.search("[‎‏‪-‮⁦-⁩ـ]", a):
            hard.append(f"{k}: bidi mark or tatweel")
        if re.search("[٠-٩۰-۹]", a):
            hard.append(f"{k}: Arabic-Indic digits (use 0-9)")
        if re.search("[ٌ-ْٰ]", a):
            soft.append(f"{k}: tashkeel (only tanween fath allowed)")
        if re.search(r"\[\d\]", e) and "".join(re.findall(r"\[\d\](?:[./:\-]\[\d\])+", e)) != "".join(re.findall(r"\[\d\](?:[./:\-]\[\d\])+", a)):
            hard.append(f"{k}: number group like [0].[1] changed")
        le, la = e.split("\n"), a.split("\n")
        if len(la) > len(le):
            hard.append(f"{k}: {len(la)} lines > {len(le)}")
        lim = max(MIN_LINE, int(max(len(visible(x)) for x in le) * SLACK + 0.999))
        for x in la:
            if len(visible(x)) > lim:
                soft.append(f"{k}: line {len(visible(x))} > {lim}: {x}")
        if re.search(r"[A-Za-z]{3,}", visible(a)) and re.search("[؀-ۿ]", a):
            words = [w for w in re.findall(r"[A-Za-z]{3,}", visible(a)) if w not in ("Joy", "Con", "Nintendo", "Switch", "Online", "CPU", "Mario", "Party", "Amiibo", "amiibo", "Superstars", "Lv", "Ver", "Mii", "HOME")]
            if words:
                soft.append(f"{k}: latin words {words}")
    if not quiet:
        for h in hard:
            print("ERROR", h)
        for s in soft:
            print("warn ", s)
    print(f"{ar_path}: {len(ar)}/{len(en)} entries, {len(hard)} errors, {len(soft)} warnings")
    return not hard


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ok = all([check(p) for p in sys.argv[1:]])
    sys.exit(0 if ok else 1)
