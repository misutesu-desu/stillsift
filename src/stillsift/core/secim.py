"""Rules that decide which frames are written.

Every selection mode splits frames into buckets:
  hepsi     every frame in its own bucket
  her_n     frame index // n
  saniyede  elapsed time * n
  toplam    elapsed time * n / range duration, so the range is split into n equal parts
  sahne     new bucket when the color distribution changes clearly

Normally the first frame of each bucket is taken. With en_net the sharpest frame
of the bucket is taken. So a "2 frames per second" or "300 frames in total" request
is met with the sharpest frame in that interval instead of the frame at that moment.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import List, Optional

from .olcum import dagilim_farki, dhash, hamming, renk_dagilimi
from .video import Kare

MODLAR = ("hepsi", "her_n", "saniyede", "toplam", "sahne")


@dataclass
class SecimAyari:
    mod: str = "hepsi"
    deger: float = 1
    en_net: bool = False
    sahne_esigi: float = 0.35
    en_kisa_sahne: float = 0.4

    def dogrula(self, aralik_suresi: float) -> None:
        if self.mod not in MODLAR:
            raise ValueError(f"Unknown selection mode: {self.mod}")
        if self.mod in ("her_n", "saniyede", "toplam") and not self.deger > 0:
            raise ValueError("The selection value must be greater than zero.")
        if self.mod == "toplam" and aralik_suresi <= 0:
            raise ValueError("N in total needs the video length, and it could not be read.")


@dataclass
class FiltreAyari:
    netlik_esigi: Optional[float] = None
    benzerlik_esigi: Optional[int] = None


class Secici:
    def __init__(self, ayar: SecimAyari, aralik_suresi: float = 0.0):
        ayar.dogrula(aralik_suresi)
        self.ayar = ayar
        self.aralik_suresi = aralik_suresi
        self._ilk_sira: Optional[int] = None
        self._ilk_zaman: Optional[float] = None
        self._son_kova: Optional[int] = None
        self._aday: Optional[Kare] = None
        self._aday_kova: Optional[int] = None
        # scene mode
        self._sahne = 0
        self._onceki_dagilim = None
        self._son_kesim = 0.0

    @property
    def her_kare_cozulmeli(self) -> bool:
        return self.ayar.en_net or self.ayar.mod in ("hepsi", "sahne")

    def _baslat(self, sira: int, zaman: float) -> None:
        if self._ilk_sira is None:
            self._ilk_sira = sira
            self._ilk_zaman = zaman
            self._son_kesim = zaman

    def _zaman_kovasi(self, sira: int, zaman: float) -> int:
        a = self.ayar
        if a.mod == "hepsi":
            return sira
        if a.mod == "her_n":
            return (sira - self._ilk_sira) // max(1, int(a.deger))
        gecen = max(0.0, zaman - self._ilk_zaman)
        if a.mod == "saniyede":
            return math.floor(gecen * a.deger + 1e-9)
        # total
        n = max(1, int(a.deger))
        return min(n - 1, math.floor(gecen * n / self.aralik_suresi + 1e-9))

    def cozulsun_mu(self, sira: int, zaman: float) -> bool:
        if self.her_kare_cozulmeli:
            return True
        self._baslat(sira, zaman)
        return self._zaman_kovasi(sira, zaman) != self._son_kova

    def _kova(self, kare: Kare) -> int:
        if self.ayar.mod != "sahne":
            return self._zaman_kovasi(kare.sira, kare.zaman)
        dagilim = renk_dagilimi(kare.goruntu)
        if self._onceki_dagilim is not None:
            fark = dagilim_farki(self._onceki_dagilim, dagilim)
            if fark > self.ayar.sahne_esigi and kare.zaman - self._son_kesim >= self.ayar.en_kisa_sahne:
                self._sahne += 1
                self._son_kesim = kare.zaman
        self._onceki_dagilim = dagilim
        return self._sahne

    def besle(self, kare: Kare) -> List[Kare]:
        """Evaluates the frame, returns the frames ready to be written."""
        if kare.goruntu is None:
            return []
        self._baslat(kare.sira, kare.zaman)
        kova = self._kova(kare)

        if not self.ayar.en_net:
            if kova == self._son_kova:
                return []
            self._son_kova = kova
            return [kare]

        cikan: List[Kare] = []
        if self._aday is not None and kova != self._aday_kova:
            cikan.append(self._aday)
            self._aday = None
        if self._aday is None or kare.netlik > self._aday.netlik:
            self._aday = kare
            self._aday_kova = kova
        return cikan

    def bitir(self) -> List[Kare]:
        if self._aday is None:
            return []
        kare, self._aday = self._aday, None
        return [kare]


class Filtre:
    """Filters out selected frames by blur and by similarity to the previously written frame."""

    def __init__(self, ayar: FiltreAyari):
        self.ayar = ayar
        self._son_ozet: Optional[int] = None
        self.atlanan_bulanik = 0
        self.atlanan_benzer = 0

    def gecer_mi(self, kare: Kare) -> bool:
        a = self.ayar
        if a.netlik_esigi is not None and kare.netlik < a.netlik_esigi:
            self.atlanan_bulanik += 1
            return False
        if a.benzerlik_esigi is not None:
            ozet = dhash(kare.goruntu)
            if self._son_ozet is not None and hamming(ozet, self._son_ozet) <= a.benzerlik_esigi:
                self.atlanan_benzer += 1
                return False
            self._son_ozet = ozet
        return True
