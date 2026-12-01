import pytest

from kare_ayirici.core.video import VideoHatasi, bilgi_al, kareleri_gez, onizleme, ornekle


def test_bilgi(degisen_video):
    b = bilgi_al(degisen_video)
    assert (b.genislik, b.yukseklik) == (320, 240)
    assert b.fps == pytest.approx(25)
    assert b.kare_sayisi == 100
    assert b.sure == pytest.approx(4.0)


def test_olmayan_dosya(tmp_path):
    with pytest.raises(VideoHatasi):
        bilgi_al(tmp_path / "yok.mp4")


def test_video_olmayan_dosya(tmp_path):
    d = tmp_path / "metin.mp4"
    d.write_text("video değil", encoding="utf-8")
    with pytest.raises(VideoHatasi):
        bilgi_al(d)


def test_zamanlar_ve_siralar(degisen_video):
    kareler = list(kareleri_gez(degisen_video))
    assert [k.sira for k in kareler] == list(range(100))
    assert kareler[10].zaman == pytest.approx(0.4, abs=1e-3)
    assert all(k.goruntu is not None for k in kareler)


def test_aralik(degisen_video):
    kareler = list(kareleri_gez(degisen_video, baslangic=1.0, bitis=2.0))
    assert len(kareler) == 25
    assert kareler[0].sira == 25
    assert kareler[0].zaman == pytest.approx(1.0, abs=1e-3)


def test_cozmeden_gecme(degisen_video):
    kareler = list(kareleri_gez(degisen_video, cozulsun_mu=lambda s, z: s % 10 == 0))
    cozulen = [k.sira for k in kareler if k.goruntu is not None]
    assert cozulen == list(range(0, 100, 10))


def test_durdurma(degisen_video):
    sayac = {"n": 0}

    def dur():
        sayac["n"] += 1
        return sayac["n"] > 5

    assert len(list(kareleri_gez(degisen_video, dur=dur))) == 5


def test_onizleme_ve_ornek(degisen_video):
    assert onizleme(degisen_video).shape == (240, 320, 3)
    assert len(ornekle(degisen_video, 8)) == 8
