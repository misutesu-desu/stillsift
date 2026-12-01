"""Writing frames to disk: file name, format, size, CSV log and contact sheet."""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

import cv2
import numpy as np

BICIMLER = ("png", "jpg", "webp")
VARSAYILAN_SABLON = "frame_{frame}"
SABLON_ALANLARI = ("video", "frame", "time", "index")
# Field names used before the rename, still accepted in saved templates.
ESKI_ALANLAR = {"kare": "frame", "zaman": "time", "sira": "index"}
KONTAK_ADI = "_contact_sheet.jpg"
CSV_ADI = "_frames.csv"

_YASAK = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


@dataclass
class CiktiAyari:
    bicim: str = "png"
    kalite: int = 95
    en_uzun_kenar: Optional[int] = None
    ad_sablonu: str = VARSAYILAN_SABLON
    csv: bool = False
    kontak: bool = False


def zaman_metni(saniye: float) -> str:
    """Time fit for a file name: 00-01-04-920, that is hour-minute-second-millisecond."""
    ms_toplam = max(0, int(round(saniye * 1000)))
    s, kalan = divmod(ms_toplam, 3_600_000)
    d, kalan = divmod(kalan, 60_000)
    sn, ms = divmod(kalan, 1000)
    return f"{s:02d}-{d:02d}-{sn:02d}-{ms:03d}"


SABLON_HATALARI = {
    "sablon_bos": "The file name template is empty.",
    "sablon_bilinmeyen": "Unknown field: {alan}",
    "sablon_numarasiz": "Add {frame}, {time} or {index}, otherwise every frame gets the same name.",
    "sablon_karakter": r'File names cannot contain < > : " / \ | ? *',
}


def sablon_hatasi(sablon: str) -> Optional[Tuple[str, dict]]:
    """(error key, values) on a problem, None otherwise. The interface translates the key."""
    if not sablon.strip():
        return "sablon_bos", {}
    alanlar = [ESKI_ALANLAR.get(a, a) for a in re.findall(r"{([^{}]*)}", sablon)]
    bilinmeyen = [a for a in alanlar if a not in SABLON_ALANLARI]
    if bilinmeyen:
        return "sablon_bilinmeyen", {"alan": "{" + bilinmeyen[0] + "}"}
    if "frame" not in alanlar and "time" not in alanlar and "index" not in alanlar:
        return "sablon_numarasiz", {}
    if _YASAK.search(re.sub(r"{[^{}]*}", "", sablon)):
        return "sablon_karakter", {}
    return None


def sablonu_dogrula(sablon: str) -> Optional[str]:
    """Returns the English description on a problem, None otherwise."""
    hata = sablon_hatasi(sablon)
    if hata is None:
        return None
    anahtar, degerler = hata
    metin = SABLON_HATALARI[anahtar]
    return metin.replace("{alan}", degerler["alan"]) if degerler else metin


def dosya_adi(sablon: str, video: str, kare_no: int, zaman: float, sira_no: int,
              bicim: str, basamak: int = 6) -> str:
    degerler = {
        "video": _YASAK.sub("_", video),
        "frame": f"{kare_no:0{basamak}d}",
        "time": zaman_metni(zaman),
        "index": f"{sira_no:0{basamak}d}",
    }
    ad = re.sub(r"{([^{}]*)}", lambda m: degerler.get(ESKI_ALANLAR.get(m.group(1), m.group(1)), m.group(0)), sablon)
    return f"{ad}.{bicim}"


def boyutlandir(goruntu: np.ndarray, en_uzun_kenar: Optional[int]) -> np.ndarray:
    if not en_uzun_kenar:
        return goruntu
    y, g = goruntu.shape[:2]
    uzun = max(y, g)
    if uzun <= en_uzun_kenar:
        return goruntu
    oran = en_uzun_kenar / uzun
    return cv2.resize(goruntu, (max(1, round(g * oran)), max(1, round(y * oran))),
                      interpolation=cv2.INTER_AREA)


def kodla(goruntu: np.ndarray, bicim: str, kalite: int = 95) -> bytes:
    if bicim == "jpg":
        ok, veri = cv2.imencode(".jpg", goruntu, [cv2.IMWRITE_JPEG_QUALITY, kalite])
    elif bicim == "webp":
        ok, veri = cv2.imencode(".webp", goruntu, [cv2.IMWRITE_WEBP_QUALITY, kalite])
    elif bicim == "png":
        ok, veri = cv2.imencode(".png", goruntu, [cv2.IMWRITE_PNG_COMPRESSION, 3])
    else:
        raise ValueError(f"Unknown format: {bicim}")
    if not ok:
        raise RuntimeError("Could not encode the frame.")
    return veri.tobytes()


def yaz(dosya: Path, goruntu: np.ndarray, bicim: str, kalite: int = 95) -> None:
    # cv2.imwrite fails silently on paths with Turkish characters.
    Path(dosya).write_bytes(kodla(goruntu, bicim, kalite))


def oku(dosya: Path) -> Optional[np.ndarray]:
    veri = np.fromfile(str(dosya), dtype=np.uint8)
    if veri.size == 0:
        return None
    return cv2.imdecode(veri, cv2.IMREAD_COLOR)


class CsvKaydi:
    ALANLAR = ("file", "frame", "time_s", "sharpness")

    def __init__(self, dosya: Path):
        self._f = open(dosya, "w", newline="", encoding="utf-8-sig")
        self._w = csv.writer(self._f)
        self._w.writerow(self.ALANLAR)

    def ekle(self, dosya_adi_: str, kare_no: int, zaman: float, netlik: float) -> None:
        self._w.writerow((dosya_adi_, kare_no, f"{zaman:.3f}", f"{netlik:.1f}"))

    def kapat(self) -> None:
        self._f.close()


def kontak_sayfasi(dosyalar: Sequence[Path], hedef: Path, en_fazla: int = 48,
                   sutun: int = 6, hucre_genisligi: int = 320) -> Optional[Path]:
    """Picks evenly spaced written frames and makes a single grid image."""
    if not dosyalar:
        return None
    adet = min(en_fazla, len(dosyalar))
    secilen: List[Path] = [dosyalar[int(i * len(dosyalar) / adet)] for i in range(adet)]
    kucukler = []
    for d in secilen:
        g = oku(d)
        if g is None:
            continue
        y, x = g.shape[:2]
        kucukler.append(cv2.resize(g, (hucre_genisligi, max(1, round(y * hucre_genisligi / x))),
                                   interpolation=cv2.INTER_AREA))
    if not kucukler:
        return None
    hucre_yuksekligi = max(k.shape[0] for k in kucukler)
    bosluk = 4
    sutun = min(sutun, len(kucukler))
    satir = -(-len(kucukler) // sutun)
    tuval = np.full((satir * (hucre_yuksekligi + bosluk) + bosluk,
                     sutun * (hucre_genisligi + bosluk) + bosluk, 3), 24, np.uint8)
    for i, k in enumerate(kucukler):
        r, c = divmod(i, sutun)
        y0 = bosluk + r * (hucre_yuksekligi + bosluk)
        x0 = bosluk + c * (hucre_genisligi + bosluk)
        tuval[y0:y0 + k.shape[0], x0:x0 + k.shape[1]] = k
    yaz(hedef, tuval, "jpg", 90)
    return hedef
