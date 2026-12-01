"""Kare ölçümleri: netlik, benzerlik özeti ve renk dağılımı."""

from __future__ import annotations

import cv2
import numpy as np

_OLCUM_GENISLIGI = 640


def _kucult(goruntu: np.ndarray, genislik: int) -> np.ndarray:
    y, g = goruntu.shape[:2]
    if g <= genislik:
        return goruntu
    return cv2.resize(goruntu, (genislik, max(1, round(y * genislik / g))), interpolation=cv2.INTER_AREA)


def _gri(goruntu: np.ndarray) -> np.ndarray:
    if goruntu.ndim == 2:
        return goruntu
    return cv2.cvtColor(goruntu, cv2.COLOR_BGR2GRAY)


def netlik(goruntu: np.ndarray) -> float:
    """Laplace varyansı. Bulanık karede düşük, keskin kenarlı karede yüksek.

    Ölçüm 640 px genişliğe küçültülmüş karede yapılır, böylece puan
    çözünürlükten büyük ölçüde bağımsız kalır ve 4K videoda da hızlıdır.
    """
    gri = _gri(_kucult(goruntu, _OLCUM_GENISLIGI))
    return float(cv2.Laplacian(gri, cv2.CV_64F).var())


def dhash(goruntu: np.ndarray) -> int:
    """64 bitlik fark özeti. Benzer karelerin özetleri arasında az bit farklıdır."""
    gri = cv2.resize(_gri(goruntu), (9, 8), interpolation=cv2.INTER_AREA)
    bitler = (gri[:, 1:] > gri[:, :-1]).flatten()
    deger = 0
    for bit in bitler:
        deger = (deger << 1) | int(bit)
    return deger


def hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


def renk_dagilimi(goruntu: np.ndarray) -> np.ndarray:
    """Sahne karşılaştırması için normalize edilmiş HSV histogramı."""
    hsv = cv2.cvtColor(_kucult(goruntu, 160), cv2.COLOR_BGR2HSV)
    hist = cv2.calcHist([hsv], [0, 1, 2], None, [8, 8, 8], [0, 180, 0, 256, 0, 256])
    cv2.normalize(hist, hist)
    return hist


def dagilim_farki(a: np.ndarray, b: np.ndarray) -> float:
    """0 aynı, 1 tamamen farklı."""
    return float(cv2.compareHist(a, b, cv2.HISTCMP_BHATTACHARYYA))
