"""Builds a single file KareAyirici.exe for Windows.

Usage: python tools/derle.py
Requirements: pip install .[build]
Output: dist/KareAyirici.exe
"""

import os
import subprocess
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
ASSETS = KOK / "src" / "kare_ayirici" / "assets"


def main() -> int:
    komut = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--clean", "--onefile", "--windowed",
        "--name", "KareAyirici",
        "--icon", str(ASSETS / "ikon.ico"),
        "--add-data", f"{ASSETS}{os.pathsep}kare_ayirici/assets",
        "--collect-all", "tkinterdnd2",
        "--paths", str(KOK / "src"),
        str(KOK / "calistir.py"),
    ]
    return subprocess.call(komut, cwd=KOK)


if __name__ == "__main__":
    sys.exit(main())
