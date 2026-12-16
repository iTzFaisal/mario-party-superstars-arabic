"""Build the user-facing release: dist/Mario-Party-Superstars-Arabic.zip

  uv run tools/build_patches.py        # refresh patches/ from work/rom + dist/ first
  uv run tools/build_release.py

Creates a single-file Windows program (PyInstaller) containing the installer and the patches, then zips it
with the install guide and font licenses. No game files are included: the program rebuilds the mod from
the user's own copy of the game.
"""
import hashlib
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
NAME = "Mario-Party-Superstars-Arabic"  # release file names; the Eden mod name is MOD_NAME in installer/install.py
EXTRAS = [
    ("docs/INSTALL.md", "README.md"),
    ("LICENSE", "LICENSE.txt"),
    ("fonts/NotoKufiArabic-OFL.txt", "licenses/NotoKufiArabic-OFL.txt"),
    ("fonts/Lalezar-OFL.txt", "licenses/Lalezar-OFL.txt"),
]


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    if not (REPO / "patches" / "manifest.json").exists():
        sys.exit("patches/ not found - run tools/build_patches.py first.")
    work = REPO / "work" / "pyinstaller"
    sep = ";" if sys.platform == "win32" else ":"
    cmd = [
        "uv", "run", "--with", "pyinstaller", "--with", "pycryptodome", "--with", "cryptography",
        "--with", "bsdiff4", "--with", "zstandard", "--with", "lz4", "--",
        "pyinstaller", "--noconfirm", "--onefile", "--console",
        "--name", NAME,
        "--paths", str(REPO / "installer"),
        "--add-data", f"{REPO / 'patches'}{sep}patches",
        "--distpath", str(work / "dist"), "--workpath", str(work / "build"), "--specpath", str(work),
        str(REPO / "installer" / "install.py"),
    ]
    print(">", " ".join(cmd))
    subprocess.run(cmd, check=True, cwd=REPO)
    exe = work / "dist" / (NAME + (".exe" if sys.platform == "win32" else ""))

    dist = REPO / "dist"
    dist.mkdir(exist_ok=True)
    out = dist / f"{NAME}.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(exe, f"{NAME}/{exe.name}")
        for src, dst in EXTRAS:
            z.write(REPO / src, f"{NAME}/{dst}")
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    (dist / f"{out.name}.sha256").write_text(f"{digest}  {out.name}\n", encoding="utf-8")
    shutil.copy(exe, dist / exe.name)
    print(f"\n{out} ({out.stat().st_size / 1e6:.1f} MB)\nsha256 {digest}")


if __name__ == "__main__":
    main()
