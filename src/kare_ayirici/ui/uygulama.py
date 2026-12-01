"""Main window."""

from __future__ import annotations

import ctypes
import os
import queue
import statistics
import sys
import threading
import webbrowser
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tkinter import filedialog, messagebox
from typing import Callable, Dict, List, Optional

from .. import __version__
from ..core import cikti
from ..core.cikti import CiktiAyari
from ..core.is_ import Ilerleme, IsAyari, Sonuc, calistir, cikti_klasorleri, dolu_klasorler
from ..core.olcum import netlik
from ..core.secim import FiltreAyari, SecimAyari
from ..core.video import VIDEO_UZANTILARI, VideoBilgisi, bilgi_al, onizleme, ornekle, video_mu
from ..core.zaman import sure_metni, zaman_coz
from . import ayarlar as ayar_dosyasi
from . import tokenlar as tk_
from .bilesenler import (Dil, FilmSeridi, KaydirmaPaneli, Onay, Onizleme, Segmentler, Tema,
                         VideoListesi, cerceve, dugme, etiket, giris, olcek_ayarla, px,
                         sayi_kutusu)

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
except ImportError:  # drag and drop is optional
    TkinterDnD = None
    DND_FILES = None


SPONSOR_ADRESI = "https://github.com/sponsors/misutesu-desu"


def _kaynak(ad: str) -> Path:
    kok = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
    aday = kok / "kare_ayirici" / "assets" / ad
    return aday if aday.exists() else Path(__file__).resolve().parents[1] / "assets" / ad


def sistem_koyu_mu() -> bool:
    if sys.platform != "win32":
        return False
    try:
        import winreg

        anahtar = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                 r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize")
        deger, _ = winreg.QueryValueEx(anahtar, "AppsUseLightTheme")
        return deger == 0
    except OSError:
        return False


class Video:
    def __init__(self, yol: Path):
        self.yol = yol
        self.bilgi: Optional[VideoBilgisi] = None
        self.hata: Optional[str] = None
        self.onizleme = None
        self.onizleme_hata: Optional[str] = None
        self.netlik: Optional[float] = None
        self.istenen: set = set()


class Uygulama:
    def __init__(self, kok: tk.Tk):
        self.kok = kok
        olcek_ayarla(kok)
        self.ayar = ayar_dosyasi.yukle()
        self.dil = Dil(self.ayar["dil"] or "en")
        self.tema = Tema(self.ayar["tema"] or ("koyu" if sistem_koyu_mu() else "acik"))
        self.videolar: List[Video] = []
        self.secili: Optional[int] = None
        self.is_dur: Optional[threading.Event] = None
        self.is_kuyrugu: "queue.Queue" = queue.Queue()
        self.arka_kuyruk: "queue.Queue" = queue.Queue()
        # Even with hundreds of videos, open at most two video files at a time.
        self.havuz = ThreadPoolExecutor(max_workers=2)
        self.son_sonuclar: List[Sonuc] = []
        self.durum_anahtari = ("liste_bekleniyor", {})
        self.durum_hata = False

        a = self.ayar
        self.v: Dict[str, tk.Variable] = {}
        for ad in ("mod", "her_n", "saniyede", "toplam", "sahne", "bulanik_esik", "benzer_esik",
                   "bicim", "kalite", "kucult_px", "ad_sablonu"):
            self.v[ad] = tk.StringVar(value=str(a[ad]))
        for ad in ("en_net", "bulanik", "benzer", "kucult", "csv", "kontak"):
            self.v[ad] = tk.BooleanVar(value=bool(a[ad]))
        self.v["baslangic"] = tk.StringVar()
        self.v["bitis"] = tk.StringVar()
        self.kok_klasor: Optional[Path] = Path(a["kok_klasor"]) if a["kok_klasor"] else None

        kok.title(self.dil("baslik"))
        kok.minsize(px(940), px(600))
        kok.geometry(f"{px(1080)}x{px(720)}")
        try:
            self._ikon = tk.PhotoImage(file=str(_kaynak("ikon.png")))
            kok.iconphoto(True, self._ikon)
        except tk.TclError:
            pass

        self._kur()
        self._dnd_kur()
        self._durumlari_guncelle()
        self._listeyi_yenile()
        self._zamanlayici: Dict[str, str] = {}
        self._zamanla("arka", self._arka_plan_oku)
        kok.bind("<Destroy>", self._yok_edildi, add="+")

        kok.bind("<Control-o>", lambda e: self.video_ekle())
        kok.bind("<Escape>", lambda e: self.durdur())
        kok.protocol("WM_DELETE_WINDOW", self.kapat)

    # ---------- layout ----------
    def _kur(self) -> None:
        T, D = self.tema, self.dil
        T.boya(self.kok, bg="bg")

        ust = cerceve(self.kok, T, "bg")
        ust.pack(fill="x")
        etiket(ust, T, D, "baslik", boyut=tk_.FS_BASLIK, zemin="bg").pack(
            side="left", padx=px(24), pady=px(10))
        etiket(ust, T, zayif=True, boyut=tk_.FS_KUCUK, zemin="bg", mono=True,
               text=f"v{__version__}").pack(side="left", pady=(px(14), 0))
        self.tema_btn = tk.Button(ust, command=self.tema_degistir, relief="flat", bd=0,
                                  font=(tk_.YAZI, tk_.FS_KUCUK), padx=px(8), pady=px(2),
                                  cursor="hand2", highlightthickness=1)
        T.boya(self.tema_btn, bg="bg", fg="text_weak", activebackground="hover",
               activeforeground="text", highlightbackground="bg", highlightcolor="focus")
        self.tema_btn.pack(side="right", padx=(px(4), px(20)))
        self.dil_btn = tk.Button(ust, command=self.dil_degistir, relief="flat", bd=0,
                                 font=(tk_.YAZI, tk_.FS_KUCUK), padx=px(8), pady=px(2),
                                 cursor="hand2", highlightthickness=1)
        T.boya(self.dil_btn, bg="bg", fg="text_weak", activebackground="hover",
               activeforeground="text", highlightbackground="bg", highlightcolor="focus")
        D.bagla(self.dil_btn, "dil_dugme")
        self.dil_btn.pack(side="right")
        self.sponsor_btn = tk.Button(ust, command=self.sponsor_ac, relief="flat", bd=0,
                                     font=(tk_.YAZI, tk_.FS_KUCUK), padx=px(8), pady=px(2),
                                     cursor="hand2", highlightthickness=1)
        T.boya(self.sponsor_btn, bg="bg", fg="text_weak", activebackground="hover",
               activeforeground="text", highlightbackground="bg", highlightcolor="focus")
        D.bagla(self.sponsor_btn, "sponsor")
        self.sponsor_btn.pack(side="right")

        alt = cerceve(self.kok, T, "bg")
        alt.pack(fill="x", side="bottom")
        self.serit = FilmSeridi(alt, T)
        self.serit.pack(fill="x")
        satir = cerceve(alt, T, "bg")
        satir.pack(fill="x", padx=px(24), pady=px(10))
        self.durum = etiket(satir, T, zayif=True, mono=True, zemin="bg")
        self.durum.pack(side="left", fill="x", expand=True)
        self.baslat_btn = dugme(satir, T, D, "baslat", self.baslat_durdur, birincil=True, zemin="bg")
        self.baslat_btn.pack(side="right")
        self.ac_btn = dugme(satir, T, D, "klasoru_ac", self.klasoru_ac, zemin="bg")
        # Note shown once after the first successful run, does not need closing.
        self.sponsor_notu = tk.Label(alt, font=(tk_.YAZI, tk_.FS_KUCUK), anchor="w",
                                     cursor="hand2", takefocus=1)
        T.boya(self.sponsor_notu, bg="bg", fg="accent_text")
        D.bagla(self.sponsor_notu, "sponsor_notu")
        self.sponsor_notu.bind("<Button-1>", lambda e: self.sponsor_ac())
        self.sponsor_notu.bind("<Return>", lambda e: self.sponsor_ac())
        self.sponsor_gosterildi = False

        govde = cerceve(self.kok, T)
        govde.pack(fill="both", expand=True)
        govde.columnconfigure(0, weight=0, minsize=px(360))
        govde.columnconfigure(1, weight=1)
        govde.rowconfigure(0, weight=1)

        sol = cerceve(govde, T)
        sol.grid(row=0, column=0, sticky="nsew", padx=(px(24), px(12)), pady=px(16))
        self._sol_kur(sol)

        sag = KaydirmaPaneli(govde, T)
        sag.grid(row=0, column=1, sticky="nsew", padx=(px(12), px(16)), pady=(px(8), 0))
        self._sag_kur(sag.ic)

        T.dinle(lambda t: self._tema_metni())
        D.dinle(self._dil_degisti)

    def _sol_kur(self, sol: tk.Frame) -> None:
        T, D = self.tema, self.dil
        bas = cerceve(sol, T)
        bas.pack(fill="x")
        etiket(bas, T, D, "videolar", boyut=tk_.FS_ALT_BASLIK).pack(side="left")
        self.liste_ozet = etiket(bas, T, zayif=True, mono=True, boyut=tk_.FS_KUCUK)
        self.liste_ozet.pack(side="right")

        self.liste = VideoListesi(sol, T, self._secildi, self._sil)
        self.liste.pack(fill="both", expand=True, pady=(px(8), px(8)))

        d = cerceve(sol, T)
        d.pack(fill="x")
        self.ekle_btn = dugme(d, T, D, "video_ekle", self.video_ekle)
        self.ekle_btn.pack(side="left")
        self.kaldir_btn = dugme(d, T, D, "kaldir", lambda: self.secili is not None and self._sil(self.secili))
        self.kaldir_btn.pack(side="left", padx=(px(8), 0))
        self.temizle_btn = dugme(d, T, D, "temizle", self.temizle)
        self.temizle_btn.pack(side="left", padx=(px(8), 0))

        self.onizleme = Onizleme(sol, T)
        self.onizleme.pack(fill="x", pady=(px(16), px(6)))
        self.bilgi = etiket(sol, T, zayif=True, mono=True, boyut=tk_.FS_KUCUK)
        self.bilgi.pack(fill="x")
        self.netlik_bilgi = etiket(sol, T, zayif=True, mono=True, boyut=tk_.FS_KUCUK)
        self.netlik_bilgi.pack(fill="x")

    def _bolum(self, ana, anahtar: str, ilk: bool = False) -> None:
        etiket(ana, self.tema, self.dil, anahtar, boyut=tk_.FS_ALT_BASLIK).pack(
            fill="x", pady=(px(8) if ilk else px(24), px(8)))

    def _satir(self, ana, ust: int = 0) -> tk.Frame:
        f = cerceve(ana, self.tema)
        f.pack(fill="x", pady=(px(ust), 0))
        return f

    def _sag_kur(self, s: tk.Frame) -> None:
        T, D, v = self.tema, self.dil, self.v
        dolgu = cerceve(s, T)
        dolgu.pack(fill="both", expand=True, padx=(0, px(12)), pady=(0, px(16)))
        s = dolgu

        # Range
        self._bolum(s, "aralik", ilk=True)
        r = self._satir(s)
        etiket(r, T, D, "baslangic", zayif=True).pack(side="left")
        self.baslangic_giris = giris(r, T, v["baslangic"], 10)
        self.baslangic_giris.pack(side="left", padx=(px(8), px(24)))
        etiket(r, T, D, "bitis", zayif=True).pack(side="left")
        self.bitis_giris = giris(r, T, v["bitis"], 10)
        self.bitis_giris.pack(side="left", padx=(px(8), 0))
        etiket(s, T, D, "aralik_ipucu", zayif=True, boyut=tk_.FS_KUCUK).pack(fill="x", pady=(px(4), 0))

        # Selection
        self._bolum(s, "secim")
        self.mod_seg = Segmentler(self._satir(s), T, D, [
            ("hepsi", "mod_hepsi"), ("her_n", "mod_her_n"), ("saniyede", "mod_saniyede"),
            ("toplam", "mod_toplam"), ("sahne", "mod_sahne")], v["mod"])
        self.mod_seg.pack(side="left")
        self.deger_satiri = self._satir(s, 8)
        self.deger_etiket = etiket(self.deger_satiri, T, zayif=True)
        self.deger_etiket.pack(side="left")
        self.deger_kutulari = {
            "her_n": sayi_kutusu(self.deger_satiri, T, v["her_n"], 1, 100000),
            "saniyede": sayi_kutusu(self.deger_satiri, T, v["saniyede"], 1, 240),
            "toplam": sayi_kutusu(self.deger_satiri, T, v["toplam"], 1, 1000000, 8),
            "sahne": sayi_kutusu(self.deger_satiri, T, v["sahne"], 1, 100),
        }
        self.en_net_onay = Onay(self._satir(s, 8), T, D, "en_net", v["en_net"])
        self.en_net_onay.pack(side="left")
        v["mod"].trace_add("write", lambda *a: self._durumlari_guncelle())

        # Filtering
        self._bolum(s, "eleme")
        r = self._satir(s)
        self.bulanik_onay = Onay(r, T, D, "bulanik_atla", v["bulanik"], self._durumlari_guncelle)
        self.bulanik_onay.pack(side="left")
        self.bulanik_kutu = sayi_kutusu(r, T, v["bulanik_esik"], 1, 100000)
        self.bulanik_kutu.pack(side="left", padx=(px(8), 0))
        r = self._satir(s, 8)
        self.benzer_onay = Onay(r, T, D, "benzer_atla", v["benzer"], self._durumlari_guncelle)
        self.benzer_onay.pack(side="left")
        self.benzer_kutu = sayi_kutusu(r, T, v["benzer_esik"], 0, 64, 4)
        self.benzer_kutu.pack(side="left", padx=(px(8), 0))
        etiket(s, T, D, "benzer_ipucu", zayif=True, boyut=tk_.FS_KUCUK).pack(fill="x", pady=(px(4), 0))

        # Output
        self._bolum(s, "kayit")
        r = self._satir(s)
        etiket(r, T, D, "klasor", zayif=True, width=10).pack(side="left")
        self.klasor_etiket = etiket(r, T, mono=True)
        self.klasor_etiket.pack(side="left", fill="x", expand=True)
        r = self._satir(s, 6)
        etiket(r, T, text="", width=10).pack(side="left")
        self.klasor_btn = dugme(r, T, D, "degistir", self.klasor_sec)
        self.klasor_btn.pack(side="left")
        self.sifirla_btn = dugme(r, T, D, "sifirla", self.klasor_sifirla)
        self.sifirla_btn.pack(side="left", padx=(px(8), 0))

        r = self._satir(s, 12)
        etiket(r, T, D, "bicim", zayif=True, width=10).pack(side="left")
        self.bicim_seg = Segmentler(r, T, D, [("png", "png"), ("jpg", "jpg"), ("webp", "webp")], v["bicim"])
        self.bicim_seg.pack(side="left")
        self.kalite_etiket = etiket(r, T, D, "kalite", zayif=True)
        self.kalite_etiket.pack(side="left", padx=(px(24), px(8)))
        self.kalite_kutu = sayi_kutusu(r, T, v["kalite"], 1, 100, 4)
        self.kalite_kutu.pack(side="left")
        v["bicim"].trace_add("write", lambda *a: self._durumlari_guncelle())

        r = self._satir(s, 8)
        self.kucult_onay = Onay(r, T, D, "kucult", v["kucult"], self._durumlari_guncelle)
        self.kucult_onay.pack(side="left")
        self.kucult_kutu = sayi_kutusu(r, T, v["kucult_px"], 16, 16384)
        self.kucult_kutu.pack(side="left", padx=(px(8), 0))

        r = self._satir(s, 12)
        etiket(r, T, D, "ad_sablonu", zayif=True, width=10).pack(side="left")
        self.sablon_giris = giris(r, T, v["ad_sablonu"], 28)
        self.sablon_giris.pack(side="left", fill="x", expand=True)
        r = self._satir(s, 4)
        etiket(r, T, text="", width=10).pack(side="left")
        self.sablon_bilgi = etiket(r, T, zayif=True, boyut=tk_.FS_KUCUK)
        self.sablon_bilgi.pack(side="left", fill="x", expand=True)
        v["ad_sablonu"].trace_add("write", lambda *a: self._sablon_ornegi())

        self.csv_onay = Onay(self._satir(s, 12), T, D, "csv", v["csv"])
        self.csv_onay.pack(side="left")
        self.kontak_onay = Onay(self._satir(s, 4), T, D, "kontak", v["kontak"])
        self.kontak_onay.pack(side="left")


    # ---------- drag and drop ----------
    def _dnd_kur(self) -> None:
        self.dnd = TkinterDnD is not None and hasattr(self.kok, "drop_target_register")
        if not self.dnd:
            return
        self.kok.drop_target_register(DND_FILES)
        self.kok.dnd_bind("<<Drop>>", self._birakildi)

    def _birakildi(self, olay) -> None:
        if self.is_dur is None:
            self.dosyalari_ekle([Path(p) for p in self.kok.tk.splitlist(olay.data)])

    # ---------- status and text ----------
    def _tema_metni(self) -> None:
        self.tema_btn.configure(text=self.dil("tema_acik" if self.tema.ad == "koyu" else "tema_koyu"))

    def _dil_degisti(self) -> None:
        self.kok.title(self.dil("baslik"))
        self._tema_metni()
        self._durumlari_guncelle()
        self._listeyi_yenile()
        self._bilgiyi_goster()
        self._durumu_yaz()

    def _durumu_ayarla(self, anahtar: str, hata: bool = False, **degerler) -> None:
        self.durum_anahtari = (anahtar, degerler)
        self.durum_hata = hata
        self._durumu_yaz()

    def _durumu_yaz(self) -> None:
        anahtar, degerler = self.durum_anahtari
        self.durum.configure(text=self.dil(anahtar, **degerler),
                             fg=self.tema.t["danger_text" if self.durum_hata else "text_weak"])

    def _durumlari_guncelle(self) -> None:
        v = self.v
        mod = v["mod"].get()
        calisiyor = self.is_dur is not None
        for ad, kutu in self.deger_kutulari.items():
            kutu.pack_forget()
        if mod == "hepsi":
            self.deger_etiket.configure(text="")
            self.deger_satiri.pack_forget()
        else:
            self.deger_satiri.pack(fill="x", pady=(px(8), 0), after=self.mod_seg.master)
            self.deger_etiket.configure(text=self.dil("deger_" + mod))
            self.deger_kutulari[mod].pack(side="left", padx=(px(8), 0))
        self.en_net_onay.yazi.configure(text=self.dil("en_net_sahne" if mod == "sahne" else "en_net"))
        hepsi = mod == "hepsi"
        etkin = not calisiyor
        self.en_net_onay.etkin(etkin and not hepsi)
        for o in (self.bulanik_onay, self.benzer_onay, self.kucult_onay, self.csv_onay, self.kontak_onay):
            o.etkin(etkin)
        self.mod_seg.etkin(etkin)
        self.bicim_seg.etkin(etkin)
        durum = "normal" if etkin else "disabled"
        for k in self.deger_kutulari.values():
            k.configure(state=durum)
        self.bulanik_kutu.configure(state=durum if v["bulanik"].get() else "disabled")
        self.benzer_kutu.configure(state=durum if v["benzer"].get() else "disabled")
        self.kucult_kutu.configure(state=durum if v["kucult"].get() else "disabled")
        self.kalite_kutu.configure(state=durum if v["bicim"].get() != "png" else "disabled")
        self.kalite_etiket.configure(fg=self.tema.t["text_weak" if v["bicim"].get() != "png" else "text_disabled"])
        for w in (self.baslangic_giris, self.bitis_giris, self.sablon_giris):
            w.configure(state=durum)
        for b in (self.ekle_btn, self.temizle_btn, self.klasor_btn, self.sifirla_btn):
            b.configure(state=durum)
        self.kaldir_btn.configure(state=durum if self.secili is not None else "disabled")
        self.sifirla_btn.configure(state=durum if self.kok_klasor else "disabled")
        self.baslat_btn.configure(state="normal" if (self.videolar or calisiyor) else "disabled")
        self.baslat_btn.configure(text=self.dil("durdur" if calisiyor else "baslat"))
        self._klasoru_goster()
        self._sablon_ornegi()

    def _klasoru_goster(self) -> None:
        if self.kok_klasor:
            metin_ = self.dil("klasor_kok", yol=str(self.kok_klasor))
            if len(metin_) > 60:
                metin_ = "…" + metin_[-59:]
        else:
            metin_ = self.dil("klasor_yanina")
        self.klasor_etiket.configure(text=metin_)

    def _sablon_ornegi(self) -> None:
        sablon = self.v["ad_sablonu"].get()
        hata = cikti.sablon_hatasi(sablon)
        t = self.tema.t
        if hata:
            anahtar, degerler = hata
            self.sablon_bilgi.configure(text=self.dil(anahtar, **degerler), fg=t["danger_text"])
            return
        video = self.videolar[self.secili].yol.stem if self.secili is not None else "video"
        ad = cikti.dosya_adi(sablon, video, 123, 4.92, 1, self.v["bicim"].get())
        self.sablon_bilgi.configure(
            text=self.dil("sablon_ipucu") + "\n" + self.dil("sablon_ornek", ad=ad), fg=t["text_weak"])

    # ---------- list ----------
    def _listeyi_yenile(self) -> None:
        ogeler = []
        toplam = 0.0
        for vd in self.videolar:
            if vd.hata:
                sag = self.dil("video_acilamadi")
            elif vd.bilgi:
                sag = sure_metni(vd.bilgi.sure)
                toplam += vd.bilgi.sure
            else:
                sag = "…"
            ogeler.append((vd.yol.name, sag))
        self.liste.bos_metni = self.dil("liste_bos" if self.dnd else "liste_bos_dnd_yok")
        self.liste.guncelle(ogeler, self.secili)
        self.liste_ozet.configure(
            text=self.dil("video_sayisi", n=len(self.videolar), sure=sure_metni(toplam)) if self.videolar else "")
        if self.is_dur is None and self.durum_anahtari[0] in ("liste_bekleniyor", "hazir"):
            self._durumu_ayarla("hazir" if self.videolar else "liste_bekleniyor")

    def dosyalari_ekle(self, yollar: List[Path]) -> None:
        var_olan = {vd.yol for vd in self.videolar}
        eklenen, atlanan = [], 0
        for p in yollar:
            adaylar = sorted(c for c in p.iterdir() if c.is_file()) if p.is_dir() else [p]
            for a in adaylar:
                if not video_mu(a):
                    atlanan += 1
                    continue
                if a not in var_olan:
                    var_olan.add(a)
                    eklenen.append(Video(a))
        self.videolar.extend(eklenen)
        if eklenen and self.secili is None:
            self.secili = len(self.videolar) - len(eklenen)
        for vd in eklenen:
            self._arka(lambda vd=vd: bilgi_al(vd.yol), lambda r, vd=vd: self._bilgi_geldi(vd, r))
        self._listeyi_yenile()
        if eklenen:
            self._secildi(self.secili)
        if atlanan:
            self._durumu_ayarla("atlanan_dosya", n=atlanan)
        self._durumlari_guncelle()

    def video_ekle(self) -> None:
        if self.is_dur is not None:
            return
        desen = " ".join("*" + u for u in VIDEO_UZANTILARI)
        yollar = filedialog.askopenfilenames(
            title=self.dil("video_ac_baslik"), initialdir=self.ayar["son_klasor"] or None,
            filetypes=[(self.dil("video_dosyalari"), desen), (self.dil("tum_dosyalar"), "*.*")])
        if yollar:
            self.ayar["son_klasor"] = str(Path(yollar[0]).parent)
            self.dosyalari_ekle([Path(y) for y in yollar])

    def _sil(self, i: int) -> None:
        if self.is_dur is not None or not (0 <= i < len(self.videolar)):
            return
        del self.videolar[i]
        if not self.videolar:
            self.secili = None
        else:
            self.secili = min(i, len(self.videolar) - 1)
        self._listeyi_yenile()
        self._secildi(self.secili)
        self._durumlari_guncelle()

    def temizle(self) -> None:
        if self.is_dur is not None:
            return
        self.videolar.clear()
        self.secili = None
        self._listeyi_yenile()
        self._secildi(None)
        self._durumlari_guncelle()

    def _secildi(self, i: Optional[int]) -> None:
        self.secili = i
        self.kaldir_btn.configure(state="normal" if i is not None and self.is_dur is None else "disabled")
        self._sablon_ornegi()
        self._bilgiyi_goster()
        if i is None:
            return
        vd = self.videolar[i]
        if vd.onizleme is None and vd.hata is None and "onizleme" not in vd.istenen:
            vd.istenen.add("onizleme")
            self._arka(lambda: onizleme(vd.yol), lambda r: self._onizleme_geldi(vd, r))
        if vd.netlik is None and vd.hata is None and "netlik" not in vd.istenen:
            vd.istenen.add("netlik")
            self._arka(lambda: statistics.median(netlik(k) for k in ornekle(vd.yol, 12)),
                       lambda r: self._netlik_geldi(vd, r))

    def _bilgiyi_goster(self) -> None:
        if self.secili is None:
            self.onizleme.goster(None, self.dil("onizleme_yok"))
            self.bilgi.configure(text="")
            self.netlik_bilgi.configure(text="")
            return
        vd = self.videolar[self.secili]
        if vd.hata:
            self.onizleme.goster(None, vd.hata)
        elif vd.onizleme is not None:
            self.onizleme.goster(vd.onizleme)
        elif vd.onizleme_hata:
            self.onizleme.goster(None, vd.onizleme_hata)
        else:
            self.onizleme.goster(None, self.dil("onizleme_yukleniyor"))
        b = vd.bilgi
        self.bilgi.configure(text=self.dil("bilgi", en=b.genislik, boy=b.yukseklik, fps=f"{b.fps:.3g}",
                                           kare=b.kare_sayisi, sure=sure_metni(b.sure)) if b else "")
        self.netlik_bilgi.configure(
            text=self.dil("netlik_ortanca", deger=f"{vd.netlik:.0f}") if vd.netlik is not None else "")

    def _bilgi_geldi(self, vd: Video, r) -> None:
        if isinstance(r, Exception):
            vd.hata = str(r)
        else:
            vd.bilgi = r
        self._listeyi_yenile()
        if self.secili is not None and self.secili < len(self.videolar) and self.videolar[self.secili] is vd:
            self._bilgiyi_goster()

    def _onizleme_geldi(self, vd: Video, r) -> None:
        # A failed preview does not mean the video cannot be processed.
        if isinstance(r, Exception):
            vd.onizleme_hata = str(r)
        else:
            vd.onizleme = r
        if self.secili is not None and self.secili < len(self.videolar) and self.videolar[self.secili] is vd:
            self._bilgiyi_goster()

    def _netlik_geldi(self, vd: Video, r) -> None:
        if not isinstance(r, Exception):
            vd.netlik = r
        if self.secili is not None and self.secili < len(self.videolar) and self.videolar[self.secili] is vd:
            self._bilgiyi_goster()

    # ---------- background ----------
    def _arka(self, is_: Callable, sonra: Callable) -> None:
        def calis():
            try:
                sonuc = is_()
            except Exception as h:  # carried to the interface
                sonuc = h
            self.arka_kuyruk.put((sonra, sonuc))

        self.havuz.submit(calis)

    def _arka_plan_oku(self) -> None:
        # Reschedule first: later results are handled even if a callback raises.
        self._zamanla("arka", self._arka_plan_oku)
        for _ in range(20):
            try:
                sonra, sonuc = self.arka_kuyruk.get_nowait()
            except queue.Empty:
                break
            try:
                sonra(sonuc)
            except Exception as h:  # keep the interface open, let the error land in the status line
                self._durumu_ayarla("hata_baslik", hata=True)
                print(f"could not handle the background result: {h!r}", file=sys.stderr)

    def _zamanla(self, ad: str, fn: Callable[[], None], ms: int = 50) -> None:
        self._zamanlayici[ad] = self.kok.after(ms, fn)

    def _yok_edildi(self, olay) -> None:
        if olay.widget is not self.kok:
            return
        for kimlik in self._zamanlayici.values():
            try:
                self.kok.after_cancel(kimlik)
            except tk.TclError:
                pass
        self._zamanlayici.clear()

    # ---------- folder ----------
    def klasor_sec(self) -> None:
        yol = filedialog.askdirectory(title=self.dil("klasor_sec_baslik"),
                                      initialdir=str(self.kok_klasor) if self.kok_klasor else None)
        if yol:
            self.kok_klasor = Path(yol)
            self._durumlari_guncelle()

    def klasor_sifirla(self) -> None:
        self.kok_klasor = None
        self._durumlari_guncelle()

    def klasoru_ac(self) -> None:
        hedef = None
        if self.son_sonuclar:
            hedef = next((s.klasor for s in self.son_sonuclar if s.yazilan), None)
        if hedef is None and self.secili is not None:
            yollar = [vd.yol for vd in self.videolar]
            hedef = cikti_klasorleri(yollar, self.kok_klasor)[self.secili]
        if hedef and hedef.exists() and hasattr(os, "startfile"):
            os.startfile(hedef)

    # ---------- job ----------
    def _tam_sayi(self, ad: str, anahtar: str, en_az: int) -> Optional[int]:
        try:
            n = int(self.v[ad].get().strip())
        except ValueError:
            n = en_az - 1
        if n < en_az:
            messagebox.showerror(self.dil("hata_baslik"),
                                 self.dil("hata_sayi", alan=self.dil(anahtar).rstrip(":"), en_az=en_az))
            return None
        return n

    def _is_ayari(self) -> Optional[IsAyari]:
        v = self.v
        try:
            bas = zaman_coz(v["baslangic"].get()) or 0.0
        except ValueError:
            messagebox.showerror(self.dil("hata_baslik"), self.dil("hata_zaman", alan=self.dil("baslangic")))
            return None
        try:
            bit = zaman_coz(v["bitis"].get())
        except ValueError:
            messagebox.showerror(self.dil("hata_baslik"), self.dil("hata_zaman", alan=self.dil("bitis")))
            return None
        if bit is not None and bit <= bas:
            messagebox.showerror(self.dil("hata_baslik"), self.dil("hata_aralik"))
            return None

        mod = v["mod"].get()
        secim = SecimAyari(mod=mod, en_net=bool(v["en_net"].get()) and mod != "hepsi")
        if mod in ("her_n", "saniyede", "toplam"):
            n = self._tam_sayi(mod, "deger_" + mod, 1)
            if n is None:
                return None
            secim.deger = n
        elif mod == "sahne":
            h = self._tam_sayi("sahne", "deger_sahne", 1)
            if h is None:
                return None
            secim.sahne_esigi = 0.6 - 0.5 * min(h, 100) / 100

        filtre = FiltreAyari()
        if v["bulanik"].get():
            n = self._tam_sayi("bulanik_esik", "bulanik_atla", 1)
            if n is None:
                return None
            filtre.netlik_esigi = float(n)
        if v["benzer"].get():
            n = self._tam_sayi("benzer_esik", "benzer_atla", 0)
            if n is None:
                return None
            filtre.benzerlik_esigi = min(n, 64)

        c = CiktiAyari(bicim=v["bicim"].get(), ad_sablonu=v["ad_sablonu"].get().strip(),
                       csv=bool(v["csv"].get()), kontak=bool(v["kontak"].get()))
        if c.bicim != "png":
            k = self._tam_sayi("kalite", "kalite", 1)
            if k is None:
                return None
            c.kalite = min(k, 100)
        if v["kucult"].get():
            k = self._tam_sayi("kucult_px", "kucult", 16)
            if k is None:
                return None
            c.en_uzun_kenar = k
        hata = cikti.sablon_hatasi(c.ad_sablonu)
        if hata:
            messagebox.showerror(self.dil("hata_baslik"), self.dil(hata[0], **hata[1]))
            return None
        return IsAyari(secim, filtre, c, bas, bit, self.kok_klasor)

    def baslat_durdur(self) -> None:
        if self.is_dur is not None:
            self.durdur()
            return
        if not self.videolar:
            return
        ayar = self._is_ayari()
        if ayar is None:
            return
        # Videos that cannot be opened are submitted too and reported as errors.
        yollar = [vd.yol for vd in self.videolar]
        if ayar.secim.mod == "toplam" and ayar.bitis is None:
            for vd in self.videolar:
                if vd.bilgi is not None and vd.bilgi.sure <= 0:
                    messagebox.showerror(self.dil("hata_baslik"), self.dil("hata_toplam_sure", ad=vd.yol.name))
                    return
        dolu = dolu_klasorler(yollar, ayar.kok_klasor)
        if dolu:
            liste = "\n".join(str(k) for k in dolu[:8]) + ("\n…" if len(dolu) > 8 else "")
            if not messagebox.askokcancel(self.dil("dolu_baslik"),
                                          self.dil("dolu_metin", n=len(dolu), liste=liste),
                                          icon="warning"):
                return

        self.is_dur = threading.Event()
        self.son_sonuclar = []
        self.ac_btn.pack_forget()
        self.serit.oran = 0
        self._durumu_ayarla("basliyor")
        self._durumlari_guncelle()
        dur, kuyruk = self.is_dur, self.is_kuyrugu

        def calis():
            try:
                sonuclar = calistir(yollar, ayar, lambda i: kuyruk.put(("ilerleme", i)), dur)
                kuyruk.put(("bitti", sonuclar))
            except Exception as h:  # unexpected error carried to the interface
                kuyruk.put(("hata", h))

        threading.Thread(target=calis, daemon=True).start()
        self._zamanla("is", self._is_oku)

    def durdur(self) -> None:
        if self.is_dur is not None and not self.is_dur.is_set():
            self.is_dur.set()
            self._durumu_ayarla("durduruluyor")

    def _is_oku(self) -> None:
        son: Optional[tuple] = None
        try:
            while True:
                son = self.is_kuyrugu.get_nowait()
                if son[0] != "ilerleme":
                    break
        except queue.Empty:
            pass

        if son is None or son[0] == "ilerleme":
            self._zamanla("is", self._is_oku)
            if son is not None:
                i: Ilerleme = son[1]
                self.serit.oran = i.oran
                if not self.is_dur.is_set():
                    self._durumu_ayarla("ilerleme", video_no=i.video_no, video_sayisi=i.video_sayisi,
                                        okunan=i.okunan, toplam=max(i.toplam, i.okunan),
                                        yazilan=i.yazilan)
            return

        durduruldu = self.is_dur.is_set()
        self.is_dur = None
        if son[0] == "hata":
            self._durumu_ayarla("hata_baslik", hata=True)
            self._durumlari_guncelle()
            messagebox.showerror(self.dil("hata_baslik"), str(son[1]))
            return

        sonuclar: List[Sonuc] = son[1]
        self.son_sonuclar = sonuclar
        yazilan = sum(s.yazilan for s in sonuclar)
        bulanik = sum(s.atlanan_bulanik for s in sonuclar)
        benzer = sum(s.atlanan_benzer for s in sonuclar)
        hatali = [s for s in sonuclar if s.hata]
        if durduruldu or any(s.durduruldu for s in sonuclar):
            self._durumu_ayarla("durduruldu", yazilan=yazilan)
        elif hatali:
            self.serit.oran = 1
            self._durumu_ayarla("hatali_videolar", hata=True, n=len(hatali))
        else:
            self.serit.oran = 1
            if bulanik or benzer:
                self._durumu_ayarla("bitti_atlanan", yazilan=yazilan, bulanik=bulanik, benzer=benzer)
            else:
                self._durumu_ayarla("bitti", yazilan=yazilan)
        if yazilan:
            self.ac_btn.pack(side="right", padx=(0, px(8)))
            if not hatali and not durduruldu and not self.sponsor_gosterildi:
                self.sponsor_gosterildi = True
                self.sponsor_notu.pack(fill="x", padx=px(24), pady=(0, px(10)))
        self._durumlari_guncelle()
        if hatali:
            liste = "\n".join(f"{s.video.name}: {s.hata}" for s in hatali[:10])
            messagebox.showerror(self.dil("hata_baslik"), self.dil("hata_listesi", liste=liste))

    # ---------- theme, language, closing ----------
    def sponsor_ac(self) -> None:
        webbrowser.open(SPONSOR_ADRESI)

    def tema_degistir(self) -> None:
        self.tema.ayarla("acik" if self.tema.ad == "koyu" else "koyu")
        self._durumu_yaz()
        self._durumlari_guncelle()

    def dil_degistir(self) -> None:
        self.dil.ayarla("en" if self.dil.kod == "tr" else "tr")

    def ayarlari_topla(self) -> dict:
        a = dict(self.ayar)
        a["dil"], a["tema"] = self.dil.kod, self.tema.ad
        for ad, deg in self.v.items():
            if ad in a:
                a[ad] = deg.get()
        a["kok_klasor"] = str(self.kok_klasor) if self.kok_klasor else ""
        return a

    def kapat(self) -> None:
        if self.is_dur is not None:
            if not messagebox.askyesno(self.dil("cikis_baslik"), self.dil("cikis_metin")):
                return
            self.is_dur.set()
        ayar_dosyasi.kaydet(self.ayarlari_topla())
        self.havuz.shutdown(wait=False)
        self.kok.destroy()


def kok_olustur() -> tk.Tk:
    if TkinterDnD is not None:
        try:
            return TkinterDnD.Tk()
        except (tk.TclError, RuntimeError):
            pass
    return tk.Tk()


def main(argv: Optional[List[str]] = None) -> None:
    argv = list(sys.argv[1:] if argv is None else argv)
    if sys.platform == "win32":
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("KareAyirici")
        except (AttributeError, OSError):
            pass
    kok = kok_olustur()
    if "--kontrol" in argv:
        # Builds and closes the interface without a window. For testing the built exe.
        kok.withdraw()
        app = Uygulama(kok)
        app.tema_degistir()
        app.dil_degistir()
        app.v["mod"].set("sahne")
        kok.update_idletasks()
        sorunlar = [ad for ad, var in (("surukle_birak", app.dnd), ("ikon", hasattr(app, "_ikon"))) if not var]
        kok.destroy()
        print("ok" if not sorunlar else "eksik: " + ", ".join(sorunlar))
        sys.exit(1 if sorunlar else 0)
    app = Uygulama(kok)
    dosyalar = [Path(a) for a in argv if not a.startswith("--")]
    if dosyalar:
        app.dosyalari_ekle(dosyalar)
    kok.mainloop()
