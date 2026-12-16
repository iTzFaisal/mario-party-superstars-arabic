"""Extract the English script -> text/en.json (unique strings, keyed by first 'file/label').

text/en.json = {id: {"en": markup, "refs": [file/label, ...]}}
  - USen strings, deduplicated by text.
  - EUen strings that differ from USen (metric units, date order) get their own ids: "EU:file/label".
  - Skipped (kept English/original): test.msbt, strings without any letters ("[0]", "[0].[1]", icons only).
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from bea import Bea  # noqa: E402
from markup import roundtrip_ok, to_markup, visible  # noqa: E402
from msbt import Msbt  # noqa: E402

SRC = "work/rom/Archive/mess.nx.bea"
SKIP_FILES = ("test",)


def load_script(lang, path=SRC):
    """-> {file: Msbt} for one language folder (USen, EUen, ...)"""
    out = {}
    for a in Bea(path).assets:
        if a.name.startswith(f"mess/bin/{lang}/") and a.name.endswith(".msbt"):
            out[os.path.basename(a.name)[:-5]] = Msbt(a.data())
    return out


def translatable(mk):
    return re.search(r"[A-Za-z]", visible(mk)) is not None


def main():
    us, eu = load_script("USen"), load_script("EUen")
    uniq, by_text = {}, {}

    def add(ref, mk):
        if mk in by_text:
            uniq[by_text[mk]]["refs"].append(ref)
        else:
            by_text[mk] = ref
            uniq[ref] = {"en": mk, "refs": [ref]}

    n_all = 0
    for f, m in us.items():
        for lab, s in m.items():
            n_all += 1
            assert roundtrip_ok(s), (f, lab, s)
            mk = to_markup(s)
            if f in SKIP_FILES or not translatable(mk):
                continue
            add(f"{f}/{lab}", mk)
    for f, m in eu.items():
        for lab, s in m.items():
            assert roundtrip_ok(s), (f, lab, s)
            if s == dict(us[f].items()).get(lab) or f in SKIP_FILES:
                continue
            mk = to_markup(s)
            if translatable(mk):
                add(f"EU:{f}/{lab}", mk)
    os.makedirs("text", exist_ok=True)
    json.dump(uniq, open("text/en.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(n_all, "US strings ->", len(uniq), "unique translatable strings,",
          sum(len(visible(v["en"])) for v in uniq.values()), "visible chars")


if __name__ == "__main__":
    main()
