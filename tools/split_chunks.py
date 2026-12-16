"""text/en.json -> text/chunk_NN.json  ({id: english markup}).

chunk_00.. : names (short strings from im_* name lists) - translated first to build the glossary
then the rest in file order, about MAX visible characters each.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from markup import visible  # noqa: E402

MAX = 8000
NAME_FILES = ("im_common", "im_hsmg", "im_board", "im_hsmm", "im_stamp", "im_menu", "glossary", "hs_emote_stamp")


def is_name(k, en):
    f = k.split("/")[0]
    return f in NAME_FILES and "\n" not in en and len(visible(en)) <= 48


def main():
    en = json.load(open("text/en.json", encoding="utf-8"))
    names = {k: v["en"] for k, v in en.items() if is_name(k, v["en"])}
    rest = {k: v["en"] for k, v in en.items() if k not in names}
    chunks = []
    for group in (names, rest):
        cur, n = {}, 0
        for k, s in group.items():
            cur[k] = s
            n += len(visible(s))
            if n >= MAX:
                chunks.append(cur)
                cur, n = {}, 0
        if cur:
            chunks.append(cur)
    for i, c in enumerate(chunks):
        json.dump(c, open(f"text/chunk_{i:02d}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(names), "names in", sum(1 for c in chunks if set(c) <= set(names)), "chunks;", len(chunks), "chunks total")


if __name__ == "__main__":
    main()
