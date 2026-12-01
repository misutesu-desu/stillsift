"""Builds the interface without showing a window and runs a job from start to end."""

import gc
import time
import tkinter as tk

import pytest

from kare_ayirici.ui import ayarlar, uygulama


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    try:
        kok = tk.Tk()
    except tk.TclError as h:
        pytest.skip(f"Tk is not available: {h}")
    kok.withdraw()
    a = uygulama.Uygulama(kok)
    yield a
    # Do not build a new Tk before preview and sharpness jobs finish.
    a.havuz.shutdown(wait=True)
    try:
        kok.destroy()
    except tk.TclError:
        pass  # the test already closed the window
    # Tk variables touch the interpreter during garbage collection. Do it on the main
    # thread, not on a background thread.
    del a
    gc.collect()


def bekle(app, kosul, sure=20):
    son = time.monotonic() + sure
    while time.monotonic() < son:
        app.kok.update()
        if kosul():
            return
        time.sleep(0.02)
    raise AssertionError("timed out")


def test_video_ekle_ve_cikar(app, degisen_video, sahneli_video, monkeypatch):
    app.dosyalari_ekle([degisen_video, sahneli_video, degisen_video.with_suffix(".txt")])
    assert len(app.videolar) == 2
    assert app.secili == 0
    bekle(app, lambda: all(v.bilgi for v in app.videolar))
    bekle(app, lambda: app.videolar[0].onizleme is not None and app.videolar[0].netlik is not None)

    app.v["mod"].set("toplam")
    app.v["toplam"].set("4")
    app.v["csv"].set(True)
    hatalar = []
    monkeypatch.setattr(uygulama.messagebox, "showerror", lambda *a, **k: hatalar.append(a))
    app.baslat_durdur()
    assert app.is_dur is not None
    bekle(app, lambda: app.is_dur is None)

    assert not hatalar
    assert [s.yazilan for s in app.son_sonuclar] == [4, 4]
    assert app.durum_anahtari[0] == "bitti"
    assert (app.son_sonuclar[0].klasor / "_kareler.csv").is_file()
    assert app.serit.oran == 1


def test_gecersiz_girdiler_hata_verir(app, degisen_video, monkeypatch):
    app.dosyalari_ekle([degisen_video])
    hatalar = []
    monkeypatch.setattr(uygulama.messagebox, "showerror", lambda *a, **k: hatalar.append(a))
    app.v["baslangic"].set("abc")
    app.baslat_durdur()
    app.v["baslangic"].set("3")
    app.v["bitis"].set("1")
    app.baslat_durdur()
    app.v["bitis"].set("")
    app.v["mod"].set("her_n")
    app.v["her_n"].set("0")
    app.baslat_durdur()
    assert len(hatalar) == 3
    assert app.is_dur is None


def test_dolu_klasorde_sorar(app, degisen_video, monkeypatch):
    klasor = degisen_video.with_name(degisen_video.stem + "_kareler")
    klasor.mkdir()
    (klasor / "eski.png").write_bytes(b"x")
    app.dosyalari_ekle([degisen_video])
    sorulan = []
    monkeypatch.setattr(uygulama.messagebox, "askokcancel", lambda *a, **k: sorulan.append(a) or False)
    app.baslat_durdur()
    assert sorulan and app.is_dur is None


def test_tema_dil_ve_ayarlar(app):
    ilk_tema, ilk_dil = app.tema.ad, app.dil.kod
    app.tema_degistir()
    app.dil_degistir()
    assert app.tema.ad != ilk_tema and app.dil.kod != ilk_dil
    for mod in ("hepsi", "her_n", "saniyede", "toplam", "sahne"):
        app.v["mod"].set(mod)
    app.v["ad_sablonu"].set("sabit")
    assert app.sablon_bilgi.cget("fg") == app.tema.t["danger_text"]
    app.kapat()
    kayit = ayarlar.yukle()
    assert kayit["tema"] == app.tema.ad and kayit["dil"] == app.dil.kod
    assert kayit["mod"] == "sahne"


def test_acilamayan_videolar_hata_olarak_raporlanir(app, tmp_path, monkeypatch):
    bozuk = tmp_path / "bozuk.mp4"
    bozuk.write_bytes(b"")
    app.dosyalari_ekle([bozuk])
    bekle(app, lambda: app.videolar[0].hata is not None)
    hatalar = []
    monkeypatch.setattr(uygulama.messagebox, "showerror", lambda *a, **k: hatalar.append(a))
    app.baslat_durdur()
    bekle(app, lambda: app.is_dur is None)
    assert app.durum_anahtari[0] == "hatali_videolar"
    assert len(hatalar) == 1


def test_sponsor_notu_basarili_isten_sonra_bir_kez(app, degisen_video, monkeypatch):
    acilan = []
    monkeypatch.setattr(uygulama.webbrowser, "open", acilan.append)
    app.dosyalari_ekle([degisen_video])
    assert not app.sponsor_notu.winfo_ismapped() and not app.sponsor_gosterildi
    app.v["mod"].set("toplam")
    app.v["toplam"].set("2")
    app.baslat_durdur()
    bekle(app, lambda: app.is_dur is None)
    assert app.sponsor_gosterildi
    app.sponsor_ac()
    assert acilan == [uygulama.SPONSOR_ADRESI]
