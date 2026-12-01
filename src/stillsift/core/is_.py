"""Job runner that processes one or more videos from start to end."""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, List, Optional, Sequence

from . import cikti
from .cikti import CiktiAyari
from .secim import Filtre, FiltreAyari, SecimAyari, Secici
from .video import VideoHatasi, bilgi_al, kareleri_gez


@dataclass
class IsAyari:
    secim: SecimAyari = field(default_factory=SecimAyari)
    filtre: FiltreAyari = field(default_factory=FiltreAyari)
    cikti: CiktiAyari = field(default_factory=CiktiAyari)
    baslangic: float = 0.0
    bitis: Optional[float] = None
    kok_klasor: Optional[Path] = None


@dataclass
class Ilerleme:
    video_no: int
    video_sayisi: int
    video: Path
    okunan: int
    toplam: int
    yazilan: int

    @property
    def oran(self) -> float:
        """Completed part of the whole job, between 0 and 1."""
        ic = min(self.okunan / self.toplam, 1.0) if self.toplam > 0 else 0.0
        return (self.video_no - 1 + ic) / self.video_sayisi


@dataclass
class Sonuc:
    video: Path
    klasor: Path
    yazilan: int = 0
    atlanan_bulanik: int = 0
    atlanan_benzer: int = 0
    kontak: Optional[Path] = None
    hata: Optional[str] = None
    durduruldu: bool = False


IlerlemeGeri = Callable[[Ilerleme], None]


def cikti_klasoru(video: Path, kok: Optional[Path], ek: str = "") -> Path:
    ad = f"{video.stem}{ek}_kareler"
    return (Path(kok) / ad) if kok else video.with_name(ad)


def cikti_klasorleri(videolar: Sequence[Path], kok: Optional[Path]) -> List[Path]:
    """Separate output folder for each video.

    a.mp4 and a.mkv, or same-named videos in different folders, landing in the same folder
    get an extension and, if needed, a counter appended to their folder name.
    """
    klasorler: List[Path] = []
    gorulen = set()
    for v in videolar:
        v = Path(v)
        k = cikti_klasoru(v, kok)
        n = 1
        while str(k).lower() in gorulen:
            ek = f"_{v.suffix.lstrip('.')}" + (f"_{n}" if n > 1 else "")
            k = cikti_klasoru(v, kok, ek)
            n += 1
        gorulen.add(str(k).lower())
        klasorler.append(k)
    return klasorler


def dolu_klasorler(videolar: Sequence[Path], kok: Optional[Path]) -> List[Path]:
    """Output folders that contain files. For asking before overwriting."""
    return [k for k in cikti_klasorleri(videolar, kok) if k.is_dir() and any(k.iterdir())]


def tek_video(video: Path, ayar: IsAyari, geri: Optional[IlerlemeGeri] = None,
              dur: Optional[threading.Event] = None, video_no: int = 1,
              video_sayisi: int = 1, klasor: Optional[Path] = None) -> Sonuc:
    video = Path(video)
    klasor = klasor or cikti_klasoru(video, ayar.kok_klasor)
    sonuc = Sonuc(video, klasor)
    try:
        bilgi = bilgi_al(video)
    except VideoHatasi as h:
        sonuc.hata = str(h)
        return sonuc

    bitis = ayar.bitis if ayar.bitis is not None else (bilgi.sure or None)
    if bilgi.sure and bitis is not None:
        bitis = min(bitis, bilgi.sure)
    if bitis is not None and ayar.baslangic >= bitis:
        sonuc.hata = "The start time is after the end time or past the end of the video."
        return sonuc
    aralik = (bitis - ayar.baslangic) if bitis is not None else 0.0

    try:
        secici = Secici(ayar.secim, aralik)
    except ValueError as h:
        sonuc.hata = str(h)
        return sonuc
    filtre = Filtre(ayar.filtre)
    c = ayar.cikti
    hata = cikti.sablonu_dogrula(c.ad_sablonu)
    if hata:
        sonuc.hata = hata
        return sonuc

    toplam = int(round(aralik * bilgi.fps)) if bilgi.fps else bilgi.kare_sayisi
    basamak = max(6, len(str(bilgi.kare_sayisi)))
    yazilanlar: List[Path] = []
    kayit: Optional[cikti.CsvKaydi] = None
    okunan = 0
    son_bildirim = 0.0

    def bildir(zorla: bool = False) -> None:
        nonlocal son_bildirim
        simdi = time.monotonic()
        if geri and (zorla or simdi - son_bildirim >= 0.1):
            son_bildirim = simdi
            geri(Ilerleme(video_no, video_sayisi, video, okunan, toplam, len(yazilanlar)))

    def isle(kareler) -> None:
        for k in kareler:
            if not filtre.gecer_mi(k):
                continue
            ad = cikti.dosya_adi(c.ad_sablonu, video.stem, k.sira + 1, k.zaman,
                                 len(yazilanlar) + 1, c.bicim, basamak)
            yol = klasor / ad
            cikti.yaz(yol, cikti.boyutlandir(k.goruntu, c.en_uzun_kenar), c.bicim, c.kalite)
            yazilanlar.append(yol)
            if kayit:
                kayit.ekle(ad, k.sira + 1, k.zaman, k.netlik)

    try:
        klasor.mkdir(parents=True, exist_ok=True)
        if c.csv:
            kayit = cikti.CsvKaydi(klasor / cikti.CSV_ADI)
        for kare in kareleri_gez(video, ayar.baslangic, bitis, secici.cozulsun_mu,
                                 dur.is_set if dur else None):
            okunan += 1
            isle(secici.besle(kare))
            bildir()
        sonuc.durduruldu = dur is not None and dur.is_set()
        # Even when stopped, the pending candidate is written in sharpest frame mode.
        isle(secici.bitir())
    except OSError as h:
        sonuc.hata = f"Could not write a frame: {h}"
    except VideoHatasi as h:
        sonuc.hata = str(h)
    finally:
        if kayit:
            kayit.kapat()

    if not sonuc.durduruldu and not sonuc.hata:
        okunan = max(okunan, toplam)
    bildir(zorla=True)

    sonuc.yazilan = len(yazilanlar)
    sonuc.atlanan_bulanik = filtre.atlanan_bulanik
    sonuc.atlanan_benzer = filtre.atlanan_benzer
    if c.kontak and yazilanlar and not sonuc.hata:
        sonuc.kontak = cikti.kontak_sayfasi(yazilanlar, klasor / cikti.KONTAK_ADI)
    return sonuc


def calistir(videolar: Sequence[Path], ayar: IsAyari, geri: Optional[IlerlemeGeri] = None,
             dur: Optional[threading.Event] = None) -> List[Sonuc]:
    sonuclar = []
    klasorler = cikti_klasorleri(videolar, ayar.kok_klasor)
    for i, (v, k) in enumerate(zip(videolar, klasorler), 1):
        if dur is not None and dur.is_set():
            break
        try:
            sonuclar.append(tek_video(v, ayar, geri, dur, i, len(videolar), k))
        except Exception as h:  # an unexpected error in one video must not stop the others
            sonuclar.append(Sonuc(Path(v), k, hata=f"{type(h).__name__}: {h}"))
    return sonuclar
