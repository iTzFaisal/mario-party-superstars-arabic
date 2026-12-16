"""Build the patches bundled in the installer -> patches/manifest.json + patches/diffs/*.bsdiff

  uv run tools/build_patches.py

For every archive the mod replaces, compare the original (work/rom/Archive) with the built mod
(dist/iTzFaisal-Arabic/romfs/Archive). Each changed asset becomes an uncompressed bsdiff4 delta; the installer
decompresses the user's own asset, applies the delta and rebuilds the archive with the game's zstd settings.
Nothing from the original archives is shipped - only these deltas of what the translation changed.
After writing, the patches are applied back to the originals in a temporary folder and the result must be
byte-identical to the built mod.
"""
import hashlib
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "installer"))
import bsdiff4  # noqa: E402
from bea import Archive  # noqa: E402

ORIGINAL = Path("work/rom/Archive")
BUILT = Path("dist/iTzFaisal-Arabic/romfs/Archive")
PATCHES = Path("patches")
TITLE_ID = "01006FE013472000"
GAME_VERSION = "1.1.1"
MOD_NAME = "iTzFaisal-Arabic"
ZSTD_LEVELS = {"mess.nx.bea": 19, "font_holder.nx.bea": 19}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main():
    if not BUILT.is_dir():
        sys.exit("dist/iTzFaisal-Arabic/romfs/Archive not found - run tools/build_mod.py first.")
    diffs = PATCHES / "diffs"
    diffs.mkdir(parents=True, exist_ok=True)
    used = set()
    archives = []
    for built_path in sorted(BUILT.glob("*.bea")):
        name = built_path.name
        orig_bytes = (ORIGINAL / name).read_bytes()
        built_bytes = built_path.read_bytes()
        orig, mod = Archive(orig_bytes), Archive(built_bytes)
        if [a["name"] for a in orig.assets] != [a["name"] for a in mod.assets]:
            sys.exit(f"{name}: asset lists differ between original and built archive")
        assets = []
        for a, b in zip(orig.assets, mod.assets):
            if a["raw"] == b["raw"]:
                continue
            old, new = orig.asset_data(a["name"]), mod.asset_data(a["name"])
            delta = bsdiff4.diff(old, new)
            diff_name = f"{sha256(delta)[:24]}.bsdiff"
            (diffs / diff_name).write_bytes(delta)
            used.add(diff_name)
            assets.append({"name": a["name"], "source_sha256": sha256(old), "result_sha256": sha256(new),
                           "diff": f"diffs/{diff_name}"})
        if not assets:
            continue
        # zstd level the built archive was written with (tools/build_mod.py: text 19, fonts/UI 10)
        level = ZSTD_LEVELS.get(name, 10)
        archives.append({"name": name, "size": len(orig_bytes), "zstd_level": level,
                         "source_sha256": sha256(orig_bytes), "result_sha256": sha256(built_bytes),
                         "assets": assets})
    # drop diffs that are no longer referenced
    for p in diffs.glob("*.bsdiff"):
        if p.name not in used:
            p.unlink()
    manifest = {"format": 1, "game": "Mario Party Superstars", "title_id": TITLE_ID,
                "game_version": GAME_VERSION, "mod_name": MOD_NAME, "archives": archives}
    (PATCHES / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")

    # verify: rebuild every archive from the original with the patch data, exactly like the installer does
    for entry in archives:
        orig = Archive((ORIGINAL / entry["name"]).read_bytes())
        replacements = {}
        for asset in entry["assets"]:
            old = orig.asset_data(asset["name"])
            assert sha256(old) == asset["source_sha256"]
            new = bsdiff4.patch(old, (PATCHES / asset["diff"]).read_bytes())
            assert sha256(new) == asset["result_sha256"]
            replacements[asset["name"]] = new
        rebuilt = orig.rebuild(replacements, level=entry["zstd_level"])
        assert sha256(rebuilt) == entry["result_sha256"], entry["name"]
    total = sum(p.stat().st_size for p in diffs.glob("*.bsdiff"))
    print(f"{len(archives)} archives, {sum(len(a['assets']) for a in archives)} changed assets, "
          f"{len(used)} diff files, {total / 1e6:.2f} MB; rebuilt archives match the built mod exactly")


if __name__ == "__main__":
    main()
