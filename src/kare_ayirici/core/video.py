"""Videoyu açma, bilgisini okuma ve kareleri zamanlarıyla birlikte gezme."""

from __future__ import annotations

import ctypes
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterator, Optional

import cv2
import numpy as np

from .olcum import netlik as netlik_olc

VIDEO_UZANTILARI = (
    ".mp4", ".mkv", ".mov", ".avi", ".webm", ".m4v", ".wmv", ".flv",
    ".mpg", ".mpeg", ".ts", ".m2ts", ".3gp",
)


class VideoHatasi(Exception):
    """Video açılamadığında ya da okunamadığında."""


@dataclass
class VideoBilgisi:
    yol: Path
    genislik: int
    yukseklik: int
    fps: float
    kare_sayisi: int

    @property
    def sure(self) -> float:
        return self.kare_sayisi / self.fps if self.fps > 0 else 0.0


@dataclass
class Kare:
    """Videodan gelen tek kare. Çözülmemiş karelerde goruntu None olur."""

    sira: int
    zaman: float
    goruntu: Optional[np.ndarray] = None
    _netlik: Optional[float] = field(default=None, repr=False)

    @property
    def netlik(self) -> float:
        if self._netlik is None:
            self._netlik = netlik_olc(self.goruntu)
        return self._netlik


def video_mu(yol: Path) -> bool:
    return yol.suffix.lower() in VIDEO_UZANTILARI


def _kisa_yol(yol: Path) -> str:
    """Bazı OpenCV sürümleri ı, ş, ğ içeren yolu açamıyor. Windows'un 8.3 adını dene."""
    if sys.platform != "win32":
        return str(yol)
    tampon = ctypes.create_unicode_buffer(32768)
    n = ctypes.windll.kernel32.GetShortPathNameW(str(yol), tampon, len(tampon))
    return tampon.value if 0 < n < len(tampon) else str(yol)


def ac(yol: Path) -> cv2.VideoCapture:
    yol = Path(yol)
    if not yol.is_file():
        raise VideoHatasi(f"File not found: {yol}")
    # Önce FFmpeg arka ucu: kare sırası ve zamanı aramadan sonra da güvenilir.
    # Açamazsa OpenCV'nin seçtiği arka uç denenir.
    for aday in (str(yol), _kisa_yol(yol)):
        for arka_uc in (cv2.CAP_FFMPEG, cv2.CAP_ANY):
            cap = cv2.VideoCapture(aday, arka_uc)
            if cap.isOpened():
                # Telefon videolarındaki dönüş bilgisini uygula.
                cap.set(cv2.CAP_PROP_ORIENTATION_AUTO, 1)
                return cap
            cap.release()
    raise VideoHatasi(f"Could not open the video: {yol.name}")


def _fps(cap: cv2.VideoCapture) -> float:
    fps = cap.get(cv2.CAP_PROP_FPS)
    return fps if fps and math.isfinite(fps) and fps > 0 else 0.0


def bilgi_al(yol: Path) -> VideoBilgisi:
    cap = ac(yol)
    try:
        fps = _fps(cap)
        kare_sayisi = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        ok, kare = cap.read()
        if not ok:
            raise VideoHatasi(f"No readable frames in the video: {Path(yol).name}")
        # Dönüş uygulandıktan sonraki gerçek boyut ilk kareden gelir.
        yukseklik, genislik = kare.shape[:2]
    finally:
        cap.release()
    return VideoBilgisi(Path(yol), genislik, yukseklik, fps, kare_sayisi)


def onizleme(yol: Path, an: Optional[float] = None) -> np.ndarray:
    """Önizleme karesi. an verilmezse videonun yüzde 10'undan, en fazla 5. saniyeden."""
    cap = ac(yol)
    try:
        fps = _fps(cap)
        kare_sayisi = cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0
        if an is None:
            sure = kare_sayisi / fps if fps > 0 else 0.0
            an = min(sure * 0.1, 5.0)
        if an > 0:
            cap.set(cv2.CAP_PROP_POS_MSEC, an * 1000)
        ok, kare = cap.read()
        if not ok:
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ok, kare = cap.read()
        if not ok:
            raise VideoHatasi(f"Could not load a preview: {Path(yol).name}")
        return kare
    finally:
        cap.release()


def ornekle(yol: Path, adet: int = 24) -> list:
    """Videoya eşit aralıkla dağılmış birkaç kare. Netlik tahmini için."""
    cap = ac(yol)
    kareler = []
    try:
        toplam = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        if toplam <= 0:
            return kareler
        for i in range(adet):
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(toplam * (i + 0.5) / adet))
            ok, kare = cap.read()
            if ok:
                kareler.append(kare)
    finally:
        cap.release()
    return kareler


def kareleri_gez(
    yol: Path,
    baslangic: float = 0.0,
    bitis: Optional[float] = None,
    cozulsun_mu: Optional[Callable[[int, float], bool]] = None,
    dur: Optional[Callable[[], bool]] = None,
) -> Iterator[Kare]:
    """[baslangic, bitis) aralığındaki kareleri sırayla verir.

    cozulsun_mu(sira, zaman) False dönerse kare çözülmez ve goruntu None gelir.
    Çözmeyi atlamak "her 10 karede bir" gibi seyrek seçimlerde işi hızlandırır.
    """
    cap = ac(yol)
    try:
        fps = _fps(cap)
        # Kare hızı okunamıyorsa zaman tahmini için yaygın bir değer.
        adim = 1.0 / (fps or 25.0)
        if baslangic > 0:
            cap.set(cv2.CAP_PROP_POS_MSEC, baslangic * 1000)
        sira = int(cap.get(cv2.CAP_PROP_POS_FRAMES) or 0)
        onceki: Optional[float] = None
        while dur is None or not dur():
            if not cap.grab():
                break
            ms = cap.get(cv2.CAP_PROP_POS_MSEC)
            zaman = ms / 1000.0 if ms > 0 or sira == 0 else sira * adim
            # Zaman bilgisi bozuk akışlarda geri gitmesin ya da yerinde saymasın,
            # yoksa {zaman} şablonu dosyaları birbirinin üzerine yazar.
            if onceki is not None and zaman <= onceki:
                zaman = onceki + adim
            onceki = zaman
            if bitis is not None and zaman >= bitis:
                break
            if zaman + 1e-6 < baslangic:
                # Arama anahtar kareye düştüyse başlangıca kadar ilerle.
                sira += 1
                continue
            goruntu = None
            if cozulsun_mu is None or cozulsun_mu(sira, zaman):
                ok, goruntu = cap.retrieve()
                if not ok:
                    goruntu = None
            yield Kare(sira, zaman, goruntu)
            sira += 1
    finally:
        cap.release()
