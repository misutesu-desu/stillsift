"""Kaynaktan kurulum yapmadan çalıştırmak ve PyInstaller için giriş noktası."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from kare_ayirici.ui.uygulama import main  # noqa: E402

main()
