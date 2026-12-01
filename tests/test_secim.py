import cv2
import pytest

from conftest import dama
from kare_ayirici.core.olcum import dhash, hamming, netlik
from kare_ayirici.core.secim import Filtre, FiltreAyari, SecimAyari, Secici
from kare_ayirici.core.video import kareleri_gez


def sec(video, ayar, sure=4.0, filtre=None):
    s = Secici(ayar, sure)
    f = Filtre(filtre or FiltreAyari())
    cikan = []
    for k in kareleri_gez(video, cozulsun_mu=s.cozulsun_mu):
        cikan += [x for x in s.besle(k) if f.gecer_mi(x)]
    cikan += [x for x in s.bitir() if f.gecer_mi(x)]
    return cikan


def test_netlik_bulanigi_ayirir():
    k = dama()
    assert netlik(k) > 10 * netlik(cv2.GaussianBlur(k, (0, 0), 8))


def test_dhash_benzerlik():
    a, b = dama(16, 0), dama(16, 0)
    assert hamming(dhash(a), dhash(b)) == 0
    assert hamming(dhash(a), dhash(dama(16, 8))) > 10


@pytest.mark.parametrize("mod,deger,beklenen", [
    ("hepsi", 1, 100),
    ("her_n", 10, 10),
    ("saniyede", 2, 8),
    ("toplam", 7, 7),
])
def test_modlar(degisen_video, mod, deger, beklenen):
    assert len(sec(degisen_video, SecimAyari(mod, deger))) == beklenen


def test_her_n_siralar(degisen_video):
    assert [k.sira for k in sec(degisen_video, SecimAyari("her_n", 25))] == [0, 25, 50, 75]


def test_saniyede_zamanlari(degisen_video):
    zamanlar = [k.zaman for k in sec(degisen_video, SecimAyari("saniyede", 2))]
    assert zamanlar == pytest.approx([0.0, 0.52, 1.0, 1.52, 2.0, 2.52, 3.0, 3.52], abs=0.03)


def test_en_net_her_aralikta_keskini_secer(bulanik_video):
    secilen = sec(bulanik_video, SecimAyari("her_n", 2, en_net=True), sure=1.6)
    assert len(secilen) == 20
    assert all(k.sira % 2 == 0 for k in secilen)


def test_netlik_esigi(bulanik_video):
    esik = (netlik(dama()) + netlik(cv2.GaussianBlur(dama(), (0, 0), 8))) / 2
    secilen = sec(bulanik_video, SecimAyari(), sure=1.6, filtre=FiltreAyari(netlik_esigi=esik))
    assert [k.sira for k in secilen] == list(range(0, 40, 2))


def test_benzer_kareler_atlanir(duragan_video):
    f = FiltreAyari(benzerlik_esigi=4)
    assert len(sec(duragan_video, SecimAyari(), sure=2.0, filtre=f)) == 1


def test_degisen_kareler_atlanmaz(degisen_video):
    f = FiltreAyari(benzerlik_esigi=2)
    assert len(sec(degisen_video, SecimAyari("her_n", 5), filtre=f)) == 20


def test_sahne(sahneli_video):
    secilen = sec(sahneli_video, SecimAyari("sahne"), sure=3.6)
    assert [k.sira for k in secilen] == [0, 30, 60]


def test_sahne_en_net(sahneli_video):
    assert len(sec(sahneli_video, SecimAyari("sahne", en_net=True), sure=3.6)) == 3


def test_toplam_icin_sure_gerekir():
    with pytest.raises(ValueError):
        Secici(SecimAyari("toplam", 10), 0)


def test_gecersiz_deger():
    with pytest.raises(ValueError):
        Secici(SecimAyari("her_n", 0), 4)
