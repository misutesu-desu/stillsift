import numpy as np
import pytest

from kare_ayirici.core import cikti


def test_zaman_metni():
    assert cikti.zaman_metni(0) == "00-00-00-000"
    assert cikti.zaman_metni(3725.5) == "01-02-05-500"


def test_dosya_adi():
    ad = cikti.dosya_adi("{video}_{kare}_{zaman}", 'a:b"c', 26, 1.04, 1, "png")
    assert ad == "a_b_c_000026_00-00-01-040.png"


@pytest.mark.parametrize("sablon,gecerli", [
    ("kare_{kare}", True),
    ("{video}_{zaman}", True),
    ("{sira}", True),
    ("sabit", False),
    ("{video}", False),
    ("{bilinmeyen}_{kare}", False),
    ("a/b_{kare}", False),
    ("  ", False),
])
def test_sablon_dogrulama(sablon, gecerli):
    assert (cikti.sablonu_dogrula(sablon) is None) == gecerli


def test_boyutlandir():
    g = np.zeros((1080, 1920, 3), np.uint8)
    assert cikti.boyutlandir(g, 960).shape == (540, 960, 3)
    assert cikti.boyutlandir(g, 4000).shape == g.shape
    assert cikti.boyutlandir(g, None).shape == g.shape


@pytest.mark.parametrize("bicim", ["png", "jpg", "webp"])
def test_yaz_oku(klasor, bicim):
    g = np.full((20, 30, 3), 128, np.uint8)
    d = klasor / f"deneme.{bicim}"
    cikti.yaz(d, g, bicim)
    assert cikti.oku(d).shape == (20, 30, 3)
