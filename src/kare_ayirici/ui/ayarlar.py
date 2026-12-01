"""Kullanıcı ayarlarını oturumlar arasında saklar."""

from __future__ import annotations

import json
import os
from pathlib import Path

VARSAYILAN = {
    "dil": None,
    "tema": None,
    "mod": "hepsi",
    "her_n": "10",
    "saniyede": "1",
    "toplam": "100",
    "sahne": "50",
    "en_net": False,
    "bulanik": False,
    "bulanik_esik": "100",
    "benzer": False,
    "benzer_esik": "6",
    "kok_klasor": "",
    "bicim": "png",
    "kalite": "95",
    "kucult": False,
    "kucult_px": "1920",
    "ad_sablonu": "kare_{kare}",
    "csv": False,
    "kontak": False,
    "son_klasor": "",
}


def dosya() -> Path:
    kok = os.environ.get("APPDATA") or str(Path.home() / ".config")
    return Path(kok) / "KareAyirici" / "ayarlar.json"


def yukle() -> dict:
    ayar = dict(VARSAYILAN)
    try:
        okunan = json.loads(dosya().read_text(encoding="utf-8"))
        if isinstance(okunan, dict):
            ayar.update({k: v for k, v in okunan.items() if k in VARSAYILAN})
    except (OSError, ValueError):
        pass
    return ayar


def kaydet(ayar: dict) -> None:
    d = dosya()
    try:
        d.parent.mkdir(parents=True, exist_ok=True)
        d.write_text(json.dumps(ayar, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass
