import csv
import threading

import pytest

from kare_ayirici.core import cikti
from kare_ayirici.core.cikti import CiktiAyari
from kare_ayirici.core.is_ import IsAyari, calistir, cikti_klasoru, dolu_klasorler, tek_video
from kare_ayirici.core.secim import SecimAyari


def test_tek_video_varsayilan(degisen_video):
    s = tek_video(degisen_video, IsAyari())
    assert s.hata is None and s.yazilan == 100
    assert s.klasor == degisen_video.with_name("değişen vídeo_kareler")
    assert (s.klasor / "kare_000001.png").is_file()
    assert (s.klasor / "kare_000100.png").is_file()


def test_aralik_ve_ad(degisen_video, tmp_path):
    ayar = IsAyari(baslangic=1.0, bitis=2.0, kok_klasor=tmp_path / "çıktı",
                   cikti=CiktiAyari(ad_sablonu="{video}_{kare}"))
    s = tek_video(degisen_video, ayar)
    assert s.yazilan == 25
    adlar = sorted(p.name for p in s.klasor.iterdir())
    assert adlar[0] == "değişen vídeo_000026.png"
    assert s.klasor.parent == tmp_path / "çıktı"


def test_boyut_bicim_csv_kontak(degisen_video):
    ayar = IsAyari(secim=SecimAyari("her_n", 10),
                   cikti=CiktiAyari(bicim="webp", en_uzun_kenar=160, csv=True, kontak=True))
    s = tek_video(degisen_video, ayar)
    assert s.yazilan == 10
    ilk = cikti.oku(s.klasor / "kare_000001.webp")
    assert ilk.shape[:2] == (120, 160)
    with open(s.klasor / cikti.CSV_ADI, encoding="utf-8-sig") as f:
        satirlar = list(csv.DictReader(f))
    assert len(satirlar) == 10
    assert satirlar[1]["dosya"] == "kare_000011.webp"
    assert float(satirlar[1]["zaman_sn"]) == pytest.approx(0.4)
    assert s.kontak is not None and s.kontak.is_file()


def test_gecersiz_sablon_hata_verir(degisen_video):
    s = tek_video(degisen_video, IsAyari(cikti=CiktiAyari(ad_sablonu="sabit")))
    assert s.hata and s.yazilan == 0


def test_baslangic_sondan_sonra(degisen_video):
    s = tek_video(degisen_video, IsAyari(baslangic=10))
    assert s.hata


def test_durdurma(degisen_video, monkeypatch):
    import kare_ayirici.core.is_ as is_modulu

    # Report progress on every frame so the stop point is deterministic.
    monkeypatch.setattr(is_modulu.time, "monotonic", iter(range(0, 10**6)).__next__)
    dur = threading.Event()

    def geri(ilerleme):
        if ilerleme.okunan >= 10:
            dur.set()

    s = tek_video(degisen_video, IsAyari(), geri, dur)
    assert s.durduruldu
    assert 0 < s.yazilan < 100


def test_toplu_is_ve_ilerleme(degisen_video, sahneli_video, tmp_path):
    gelen = []
    bozuk = tmp_path / "bozuk.mp4"
    bozuk.write_text("x", encoding="utf-8")
    sonuclar = calistir([degisen_video, bozuk, sahneli_video],
                        IsAyari(secim=SecimAyari("toplam", 5)), gelen.append)
    assert [s.yazilan for s in sonuclar] == [5, 0, 5]
    assert sonuclar[1].hata
    assert gelen[-1].oran == pytest.approx(1.0)
    assert all(0 <= g.oran <= 1 for g in gelen)


def test_dolu_klasorler(degisen_video):
    assert dolu_klasorler([degisen_video], None) == []
    tek_video(degisen_video, IsAyari(secim=SecimAyari("toplam", 2)))
    assert dolu_klasorler([degisen_video], None) == [cikti_klasoru(degisen_video, None)]


def test_durdurunca_en_net_aday_yazilir(degisen_video, monkeypatch):
    import kare_ayirici.core.is_ as is_modulu

    monkeypatch.setattr(is_modulu.time, "monotonic", iter(range(0, 10**6)).__next__)
    dur = threading.Event()

    def geri(ilerleme):
        if ilerleme.okunan >= 10:
            dur.set()

    s = tek_video(degisen_video, IsAyari(secim=SecimAyari("toplam", 2, en_net=True)), geri, dur)
    assert s.durduruldu and s.yazilan == 1


def test_klasor_olusturulamazsa_digerleri_surer(degisen_video, sahneli_video):
    cikti_klasoru(degisen_video, None).write_text("a file, not a folder", encoding="utf-8")
    sonuclar = calistir([degisen_video, sahneli_video], IsAyari(secim=SecimAyari("toplam", 2)))
    assert sonuclar[0].hata and sonuclar[1].yazilan == 2


def test_ayni_adli_videolar_ayri_klasore(degisen_video, tmp_path):
    from kare_ayirici.core.is_ import cikti_klasorleri

    ikinci = degisen_video.with_suffix(".mkv")
    ikinci.write_bytes(degisen_video.read_bytes())
    k1, k2 = cikti_klasorleri([degisen_video, ikinci], None)
    assert k1 != k2 and k2.name == "değişen vídeo_mkv_kareler"
    sonuclar = calistir([degisen_video, ikinci], IsAyari(secim=SecimAyari("toplam", 3)))
    assert [s.yazilan for s in sonuclar] == [3, 3]
    assert len(list(k1.iterdir())) == 3 and len(list(k2.iterdir())) == 3
