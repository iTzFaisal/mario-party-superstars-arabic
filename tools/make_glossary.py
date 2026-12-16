"""Merge the translated name chunks (text/ar_00.json, ar_01.json) into text/glossary_names.json {English: Arabic}.
Existing glossary entries win (they hold the Jamboree names). Token-only / multi-line entries are skipped."""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from markup import TOKEN_RE  # noqa: E402

G = "text/glossary_names.json"
gl = json.load(open(G, encoding="utf-8")) if os.path.exists(G) else {}
added = 0
for n in ("00", "01"):
    en = json.load(open(f"text/chunk_{n}.json", encoding="utf-8"))
    ar = json.load(open(f"text/ar_{n}.json", encoding="utf-8"))
    for k, e in en.items():
        a = ar.get(k)
        if not a or "\n" in e or TOKEN_RE.search(e) or re.search(r"\[\d\]", e) or not re.search("[A-Za-z]", e):
            continue
        if e not in gl:
            gl[e] = a
            added += 1
json.dump(dict(sorted(gl.items())), open(G, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(gl), "glossary entries,", added, "added")
