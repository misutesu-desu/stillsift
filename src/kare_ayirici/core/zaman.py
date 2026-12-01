"""Kullanıcının yazdığı zamanı okuma ve süreyi gösterme."""

from __future__ import annotations

from typing import Optional


def zaman_coz(metin: str) -> Optional[float]:
    """'90', '1:30', '01:02:03', '1:30.5' ya da '90,5' biçimini saniyeye çevirir.

    Boş metin None döner. Anlaşılmayan metinde ValueError.
    """
    metin = metin.strip().replace(",", ".")
    if not metin:
        return None
    parcalar = metin.split(":")
    if len(parcalar) > 3 or any(not p for p in parcalar):
        raise ValueError(metin)
    toplam = 0.0
    for i, p in enumerate(parcalar):
        deger = float(p)
        if deger < 0 or (i > 0 and deger >= 60):
            raise ValueError(metin)
        toplam = toplam * 60 + deger
    return toplam


def sure_metni(saniye: float) -> str:
    saniye = int(round(saniye))
    s, kalan = divmod(saniye, 3600)
    d, sn = divmod(kalan, 60)
    return f"{s}:{d:02d}:{sn:02d}" if s else f"{d}:{sn:02d}"
