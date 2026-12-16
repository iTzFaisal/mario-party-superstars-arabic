"""Build a LayeredFS mod from your Mario Party Superstars 1.1.1 dump."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
MOD = "iTzFaisal-Arabic"
TITLE_ID = "01006FE013472000"


def run_tool(stage, script, *arguments):
    subprocess.run(
        [sys.executable, str(ROOT / "tools" / script), *map(str, arguments)],
        cwd=stage,
        env={**os.environ, "PYTHONUTF8": "1"},
        check=True,
    )


def source_archives(args, stage, manifest):
    if args.romfs:
        return args.romfs.resolve() / "Archive"
    romfs = stage / "work" / "rom"
    pattern = "^Archive/(?:" + "|".join(map(re.escape, manifest)) + ")$"
    options = []
    for source in args.nsp:
        options.extend(("--nsp", source.resolve()))
    if args.keys:
        options.extend(("--keys", args.keys.resolve()))
    run_tool(stage, "romfs_dump.py", "--title-id", TITLE_ID, "--out", romfs, "--grep", pattern, *options)
    return romfs / "Archive"


def install(args):
    destination = args.output.resolve()
    if destination.exists():
        raise ValueError(f"Output already exists: {destination}")
    manifest = json.loads((ROOT / "tools" / "romfs-1.1.1.json").read_text(encoding="utf-8"))
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".superstars-", dir=destination.parent) as directory:
        stage = Path(directory)
        source = source_archives(args, stage, manifest)
        target = stage / "work" / "rom" / "Archive"
        target.mkdir(parents=True, exist_ok=True)
        for name, expected in manifest.items():
            path = source / name
            with path.open("rb") as stream:
                actual = hashlib.file_digest(stream, "sha256").hexdigest()
            if actual != expected:
                raise ValueError(f"{name} does not match the supported RomFS. Dump the game with update 1.1.1 applied.")
            if path != target / name:
                shutil.copyfile(path, target / name)

        shutil.copytree(ROOT / "fonts", stage / "fonts")
        text = stage / "text"
        text.mkdir()
        for path in sorted((ROOT / "text").glob("ar_[0-9][0-9].json")):
            shutil.copyfile(path, text / path.name)
        shutil.copyfile(ROOT / "text" / "fixups.json", text / "fixups.json")
        for name in ("Parts.lyt", "Parts_jpuseu.lyt"):
            run_tool(stage, "bea.py", target / f"{name}.nx.bea", stage / "work" / "x" / name)
        for script in ("extract_text.py", "build_fonts.py", "build_mario_font.py", "build_mod.py"):
            run_tool(stage, script)
        built = stage / "dist" / MOD
        if {p.name for p in (built / "romfs" / "Archive").iterdir()} != manifest.keys():
            raise ValueError("The build did not produce all expected LayeredFS files.")
        built.rename(destination)
    return destination


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--romfs", type=Path, help="directory containing the dumped Archive/ folder")
    inputs.add_argument("--nsp", type=Path, action="append", help="local NSP/XCI or directory; repeat for the update")
    parser.add_argument("--keys", type=Path, help="prod.keys path; defaults to the Eden profile for --nsp")
    parser.add_argument("--output", type=Path, default=Path("dist") / MOD, help="new LayeredFS directory to create")
    args = parser.parse_args()
    if args.romfs and args.keys:
        parser.error("--keys is only needed with --nsp")
    try:
        output = install(args)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Build failed: {error}\n")
    print(f"Mod ready: {output}")


if __name__ == "__main__":
    main()
