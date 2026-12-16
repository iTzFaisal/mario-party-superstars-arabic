# Mario Party Superstars (Switch) Arabic mod

<!-- Project memory for future sessions. Keep it current: commands, data flow, what breaks. -->

Title `01006FE013472000`, game version **1.1.1** (update `v131072`, base US v0). Replaces **English (USen + EUen)**
with Arabic: text, fonts (Noto Kufi Arabic 800 and Lalezar), and the five board logos and VS artwork.
Mod name `iTzFaisal-Arabic`. Follow `text/GUIDE.md` for any text. Engine: NDcube Bezel Engine (same family as
Super Mario Party Jamboree, `../smp-jamboree`), but an OLDER BEA version.

## Running the tools
- Run from the repo root with `uv run` and `PYTHONUTF8=1`. Write scripts containing Arabic with a file tool, not
  shell heredocs (they mangle Arabic and turn `\1` into control characters).
```sh
uv run tools/romfs_dump.py --title-id 01006FE013472000 --nsp "D:/Switch Games/Roms/Mario Party Superstars (NSP)(eShop)" --out work/rom --grep "(mess|font_holder|Parts)"
uv run tools/bea.py work/rom/Archive/mess.nx.bea work/x/mess        # list / extract a BEA
uv run tools/extract_text.py         # -> text/en.json (3,136 unique strings)
uv run tools/split_chunks.py         # -> text/chunk_00..14.json (00-01 = names)
uv run tools/check_ar.py text/ar_??.json  # must show 0 errors
uv run tools/build_fonts.py          # -> work/out_fonts/*_newrodin.bffnt, hsfont_emote_01.bffnt (Noto Kufi 800)
uv run tools/build_mario_font.py     # -> work/out_fonts/hsfont_mario(_out).bffnt (telop font, Lalezar)
uv run tools/build_mod.py            # -> dist/iTzFaisal-Arabic   (default: fonts text ui)
uv run tools/build_ui.py --preview work/board_art_preview
uv run tools/preview.py work/preview.png middle "النص"
uv run tools/make_glossary.py        # names chunks (ar_00/01) -> text/glossary_names.json
# release flow (see below):
uv run tools/build_patches.py        # work/rom + dist/ -> patches/ (bsdiff of changed uncompressed assets)
uv run tools/build_release.py        # PyInstaller one-file exe -> dist/Mario-Party-Superstars-Arabic.zip (+ .exe, .sha256)
uv run installer/install.py --romfs work/rom --out work/install-test/iTzFaisal-Arabic --no-pause
```

## Data flow
- `work/rom` (dump, 1.1.1) -> `work/x` (extracted) -> `text/en.json` -> `text/chunk_NN.json` -> `text/ar_NN.json`
  (+ `text/fixups.json`) -> `dist/iTzFaisal-Arabic/romfs/Archive/` (14 BEA replacements).
- Edit `text/` or `tools/`, never `work/out_fonts` or `dist/`.
- `work/`, `text/en.json`, `text/chunk_*.json` are game content: git-ignored, never committed or published.
- Release = one-click installer `Mario-Party-Superstars-Arabic.exe` (PyInstaller one-file, `installer/install.py`)
  + `docs/INSTALL.md` + licences. It bundles `patches/` (4.3 MB): per changed asset a bsdiff4 delta of the
  UNCOMPRESSED BEA asset (`patches/manifest.json` pins source/result SHA-256 of every archive and asset and the
  zstd level: mess/font_holder 19, rest 10). `installer/bea.py` decompresses the user's asset (zstandard), applies
  the delta and rewrites the archive exactly like `tools/bea.py` -> output is byte-identical to dist/ (verified).
  No built archives are shipped or committed; patches are deltas of what the translation changed (like Well Dweller).
- `installer/switchfs.py` is a copy of `tools/switchfs.py`; the installer reads NSPs/XCI/NAND with the emulator's
  keys, picks the update whose patched RomFS `Archive/font_holder.nx.bea` matches the manifest (1.1.1), extracts the
  14 archives, verifies hashes, rebuilds and writes `<emu>/load/01006FE013472000/iTzFaisal-Arabic/romfs/Archive/`.
  `--romfs DIR` takes a dumped RomFS (with Archive/), `--out`, `--emu-dir`, `--keys`, `--no-pause` also exist.

## Engine facts
- Text: `Archive/mess.nx.bea` holds every language (`mess/bin/<USen|EUen|...>/*.msbt`). USen and EUen differ in 24
  labels only (yd vs m, date order): those get `EU:file/label` ids; all other EU labels reuse the US translation.
- MSBT tags: 0:3 colour `{c}`, 0:2 size `{s}`, 0:1 font `{f}`, 1:1 plural `{p:a|b}` (param = u16 len + UTF-16 "a, b"),
  1:6 pacing `{w}`. Runtime values are literal `[0]`, `[1]` in the text; build_mod treats them as names (RTL object)
  when in the red name colour `{c:ff3502ff}` / name phrases, else as numbers (LTR, keeps `[0].[1]` order).
- Fonts: chains in `Archive/font_holder.nx.bea` -> `fonts/holder_layout.lyt` (SARC with `fcpx/*.bfcpx`):
  `hsfont_{small,middle,large}` = [extension (icons, BC7), rodinntlg (JP), newrodin (Latin)];
  `hsfont_emote_00` = [emote_01 (Latin), emote_00 (JP)]. Arabic presentation forms are added to the newrodin fonts and
  emote_01 (BC4) in `Archive/Parts_jpuseu.lyt.nx.bea`. Alef = 1.05 x Latin cap height.
- `hsfont_mario` (BC7 colour, gradient + purple outline) + `hsfont_mario_out` (BC4 black outer outline) in
  `Archive/Parts.lyt.nx.bea` = decorative title font extended with shaped Arabic from Lalezar.
- Icons (PUA): e000-e003 A/B/X/Y (position icons), e004-e00d lettered buttons, e00e/e00f +/-, e015 stick, e020 coin,
  e021 star, e023 heart.
- The game cuts glyph pixels deeper below the baseline than the ORIGINAL font's FINF height - ascent (seen: dots of
  isolated ي vanished). `tools/descent_fix.py` keeps Arabic inside it: moves detached dots up, raises isolated forms
  (<= 8 px), squashes what is left below the baseline. FINF is never changed (it sets the text scale).
- Telop font (`tools/build_mario_font.py`, Lalezar via `tools/mario_glyphs.py`): TGLP cell sizes are u8 and the
  original cell is already 235 rows, so Arabic is scaled to fit and drawn 45 px above the Latin baseline. Telop
  strings (ids with `_tlp`) use U+01C3 "ǃ" instead of "!" (raised in the telop font, mapped to "!" in newrodin).
  Colour glyphs are clipped at joining edges so the purple outline doesn't paint seams. Only forms used by telop
  strings are added (BC7 = 1 MB GPU memory per sheet): rebuild it after changing telop translations.
- Name tags / HUD names / user names are drawn with fcpx `nintendo_udsg-r_std_003` (console system fonts, no
  Arabic -> "?"). `tools/build_fcpx.py` rewrites that chain in `font_holder.nx.bea` as
  Pair(hsfont_small_newrodin.bffnt, original system fonts): Arabic/Latin from our font, everything else falls back.
- Text reveal (typewriter) runs in string order, i.e. visual order: an Arabic line types in from its left end.
  Known limitation (same in Jamboree).
- UI artwork: nested SARC/BNTX inside nine BEA archives. `tools/board_art.py` redraws the five board names and
  VS; `tools/build_ui.py` replaces 64 images without changing dimensions or repacking layout data. It preserves
  compressed blocks outside the edits. Official branding and historical screenshots are excluded from the redraw.

## Easy to break
- Translations are keyed by `file/label` (+ `EU:` prefix). Changing extraction filtering re-keys nothing, but adding
  skipped strings back changes chunk contents: append, don't reorder.
- BEA here is the 0x30-byte ASST version (no hash; data offset at +0x20, name at +0x28); every blob is followed by
  a NUL then 16-aligned, and the file ends right after the last NUL. `bea.py` reproduces originals byte-identically.
- Keep Arabic in logical order in JSON; the builder shapes and reverses. Don't pre-shape, and don't add RLM/LRM or kashida.
- Text boxes are aligned by the layouts (mostly left/centre); Arabic paragraphs are left-aligned unless layouts change.

## Testing in the emulator
- Isolated Eden only (`work/eden_test`, made by `work/mkeden.py`). Its config has
  `Paths\external_content_dirs\1\path` = the update folder so 1.1.1 is applied. Never automate the user's own Eden.
- Deploy: `uv run python work/deploy.py --title-id 01006FE013472000 --mod dist/iTzFaisal-Arabic --game "D:/Switch Games/Roms/Mario Party Superstars (NSP)(eShop)/Mario Party Superstars[01006FE013472000][US][v0].nsp" --wait 40`;
  drive with `work/ctl.py` (A=c B=x X=v Y=z + = m), screenshots in `work/shots/`.
- `work/eden_test` holds copied keys: delete it when finished.
- Installer smoke test (source or extracted exe): `--emu-dir work/eden_test/user --no-pause "D:/Switch Games/Roms/Mario Party Superstars (NSP)(eShop)"`
  (default out goes into the test Eden's `load/`), then start the test Eden and screenshot. NEVER run the installer
  without `--out`/`--emu-dir` pointing at the test Eden: it would write into the user's own Eden.
