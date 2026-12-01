"""Small tkinter widgets that follow theme and language changes."""

from __future__ import annotations

import base64
import tkinter as tk
import tkinter.font as tkfont
from typing import Callable, List, Optional, Sequence, Tuple

import cv2
import numpy as np

from . import tokenlar as tk_
from .ceviri import metin

_OLCEK = 1.0


def olcek_ayarla(kok: tk.Misc) -> None:
    """Scale pixel sizes together with text on a high DPI screen."""
    global _OLCEK
    _OLCEK = max(1.0, kok.winfo_fpixels("1i") / 96.0)


def px(n: float) -> int:
    return int(round(n * _OLCEK))


class Tema:
    def __init__(self, ad: str):
        self.ad = ad
        self._kayit: List[Tuple[tk.Misc, dict]] = []
        self._dinleyici: List[Callable[[dict], None]] = []

    @property
    def t(self) -> dict:
        return tk_.TEMALAR[self.ad]

    def boya(self, w, **roller):
        self._kayit.append((w, roller))
        w.configure(**{k: self.t[r] for k, r in roller.items()})
        return w

    def dinle(self, fn: Callable[[dict], None]) -> None:
        self._dinleyici.append(fn)
        fn(self.t)

    def ayarla(self, ad: str) -> None:
        self.ad = ad
        t = self.t
        for w, roller in self._kayit:
            w.configure(**{k: t[r] for k, r in roller.items()})
        for fn in self._dinleyici:
            fn(t)


class Dil:
    def __init__(self, kod: str):
        self.kod = kod
        self._kayit: List[Tuple[tk.Misc, str, str]] = []
        self._dinleyici: List[Callable[[], None]] = []

    def __call__(self, anahtar: str, **degerler) -> str:
        return metin(self.kod, anahtar, **degerler)

    def bagla(self, w, anahtar: str, ayar: str = "text"):
        self._kayit.append((w, anahtar, ayar))
        w.configure(**{ayar: self(anahtar)})
        return w

    def dinle(self, fn: Callable[[], None]) -> None:
        self._dinleyici.append(fn)

    def ayarla(self, kod: str) -> None:
        self.kod = kod
        for w, anahtar, ayar in self._kayit:
            w.configure(**{ayar: self(anahtar)})
        for fn in self._dinleyici:
            fn()


def yazi(boyut: int = tk_.FS_GOVDE, kalin: bool = False, mono: bool = False):
    return (tk_.MONO if mono else tk_.YAZI, boyut, "bold" if kalin else "normal")


def etiket(ana, tema: Tema, dil: Optional[Dil] = None, anahtar: Optional[str] = None,
           zayif: bool = False, boyut: int = tk_.FS_GOVDE, mono: bool = False,
           zemin: str = "surface", **kw) -> tk.Label:
    w = tk.Label(ana, font=yazi(boyut, mono=mono), anchor="w", justify="left", **kw)
    tema.boya(w, bg=zemin, fg="text_weak" if zayif else "text")
    if dil and anahtar:
        dil.bagla(w, anahtar)
    return w


def cerceve(ana, tema: Tema, zemin: str = "surface", **kw) -> tk.Frame:
    return tema.boya(tk.Frame(ana, **kw), bg=zemin)


def dugme(ana, tema: Tema, dil: Dil, anahtar: str, komut, birincil: bool = False,
          zemin: str = "surface") -> tk.Button:
    w = tk.Button(ana, command=komut, relief="flat", bd=0, cursor="hand2",
                  font=yazi(kalin=birincil), padx=px(14 if birincil else 10), pady=px(3),
                  highlightthickness=1)
    if birincil:
        tema.boya(w, bg="accent", fg="on_accent", activebackground="accent_text",
                  activeforeground="on_accent", highlightbackground=zemin,
                  highlightcolor="focus", disabledforeground="text_disabled")
    else:
        tema.boya(w, bg="surface_2", fg="text", activebackground="hover",
                  activeforeground="text", highlightbackground="line_strong",
                  highlightcolor="focus", disabledforeground="text_disabled")
    dil.bagla(w, anahtar)
    return w


def sayi_kutusu(ana, tema: Tema, degisken: tk.StringVar, en_az: int, en_cok: int,
                genislik: int = 6) -> tk.Spinbox:
    w = tk.Spinbox(ana, from_=en_az, to=en_cok, width=genislik, textvariable=degisken,
                   font=yazi(mono=True), relief="flat", bd=px(3), justify="right",
                   highlightthickness=1)
    return tema.boya(w, bg="surface_2", fg="text", insertbackground="text",
                     buttonbackground="surface_2", highlightbackground="line_strong",
                     highlightcolor="accent_text", disabledbackground="surface",
                     disabledforeground="text_disabled", selectbackground="sel",
                     selectforeground="text", readonlybackground="surface_2")


def giris(ana, tema: Tema, degisken: tk.StringVar, genislik: int = 12,
          mono: bool = True) -> tk.Entry:
    w = tk.Entry(ana, textvariable=degisken, width=genislik, font=yazi(mono=mono),
                 relief="flat", bd=px(4), highlightthickness=1)
    return tema.boya(w, bg="surface_2", fg="text", insertbackground="text",
                     highlightbackground="line_strong", highlightcolor="accent_text",
                     disabledbackground="surface", disabledforeground="text_disabled",
                     selectbackground="sel", selectforeground="text")


class Onay(tk.Frame):
    """Checkbox that fits the identity: square box, pen red when checked."""

    def __init__(self, ana, tema: Tema, dil: Dil, anahtar: str, degisken: tk.BooleanVar,
                 komut: Optional[Callable[[], None]] = None):
        super().__init__(ana, takefocus=1, highlightthickness=1, cursor="hand2")
        self.tema, self.degisken, self.komut = tema, degisken, komut
        self._etkin = True
        b = px(16)
        self.kutu = tk.Canvas(self, width=b, height=b, highlightthickness=0, bd=0)
        self.kutu.pack(side="left", padx=(px(2), px(8)), pady=px(4))
        self.yazi = tk.Label(self, font=yazi(), anchor="w", justify="left")
        self.yazi.pack(side="left", fill="x", expand=True)
        dil.bagla(self.yazi, anahtar)
        for w in (self, self.kutu, self.yazi):
            w.bind("<Button-1>", self._tikla)
        self.bind("<space>", self._tikla)
        degisken.trace_add("write", lambda *a: self._ciz())
        tema.dinle(lambda t: self._ciz())

    def _tikla(self, _olay=None):
        if not self._etkin:
            return
        self.focus_set()
        self.degisken.set(not self.degisken.get())
        if self.komut:
            self.komut()

    def etkin(self, deger: bool) -> None:
        self._etkin = deger
        self.configure(takefocus=1 if deger else 0, cursor="hand2" if deger else "")
        self._ciz()

    def _ciz(self) -> None:
        t = self.tema.t
        self.configure(bg=t["surface"], highlightbackground=t["surface"], highlightcolor=t["focus"])
        self.kutu.configure(bg=t["surface"])
        self.yazi.configure(bg=t["surface"], fg=t["text"] if self._etkin else t["text_disabled"])
        c, b = self.kutu, px(16)
        c.delete("all")
        kenar = t["line_strong"] if self._etkin else t["text_disabled"]
        if self.degisken.get():
            dolgu = t["accent"] if self._etkin else t["text_disabled"]
            c.create_rectangle(0, 0, b - 1, b - 1, fill=dolgu, outline=dolgu)
            c.create_line(b * 0.22, b * 0.52, b * 0.42, b * 0.72, b * 0.78, b * 0.3,
                          fill=t["on_accent"], width=max(2, px(2)), capstyle="round")
        else:
            c.create_rectangle(0, 0, b - 1, b - 1, fill=t["surface_2"], outline=kenar)


class Segmentler(tk.Frame):
    """Option group. A pen line under the selected one."""

    def __init__(self, ana, tema: Tema, dil: Dil, secenekler: Sequence[Tuple[str, str]],
                 degisken: tk.StringVar):
        super().__init__(ana)
        self.tema, self.degisken = tema, degisken
        self.parcalar = []
        for deger, anahtar in secenekler:
            kap = tk.Frame(self)
            kap.pack(side="left", padx=(0, px(2)))
            b = tk.Button(kap, relief="flat", bd=0, padx=px(9), pady=px(3), font=yazi(),
                          cursor="hand2", highlightthickness=1,
                          command=lambda d=deger: degisken.set(d))
            b.pack()
            dil.bagla(b, anahtar)
            cizgi = tk.Frame(kap, height=px(2))
            cizgi.pack(fill="x")
            self.parcalar.append((kap, b, cizgi, deger))
        degisken.trace_add("write", lambda *a: self._ciz())
        tema.dinle(lambda t: self._ciz())

    def etkin(self, deger: bool) -> None:
        for _, b, _, _ in self.parcalar:
            b.configure(state="normal" if deger else "disabled")

    def _ciz(self) -> None:
        t = self.tema.t
        self.configure(bg=t["surface"])
        secili = self.degisken.get()
        for kap, b, cizgi, deger in self.parcalar:
            evet = deger == secili
            kap.configure(bg=t["surface"])
            b.configure(bg=t["hover"] if evet else t["surface"],
                        fg=t["text"] if evet else t["text_weak"],
                        activebackground=t["hover"], activeforeground=t["text"],
                        highlightbackground=t["surface"], highlightcolor=t["focus"],
                        disabledforeground=t["text_disabled"])
            cizgi.configure(bg=t["accent_text"] if evet else t["surface"])


class VideoListesi(tk.Canvas):
    """Scrollable video list. Rows are drawn, a pen stripe left of the selected row."""

    def __init__(self, ana, tema: Tema, secince: Callable[[Optional[int]], None],
                 silince: Callable[[int], None]):
        super().__init__(ana, highlightthickness=1, bd=0, takefocus=1)
        self.tema, self.secince, self.silince = tema, secince, silince
        self.ogeler: List[Tuple[str, str]] = []
        self.secili: Optional[int] = None
        self.bos_metni = ""
        self.satir = px(tk_.SATIR_YUKSEKLIGI)
        self.kayma = 0
        self.f = tkfont.Font(family=tk_.YAZI, size=tk_.FS_GOVDE)
        self.fm = tkfont.Font(family=tk_.MONO, size=tk_.FS_GOVDE)
        self.bind("<Configure>", lambda e: self._ciz())
        self.bind("<Button-1>", self._tikla)
        self.bind("<MouseWheel>", self._tekerlek)
        self.bind("<Up>", lambda e: self._kaydir_secim(-1))
        self.bind("<Down>", lambda e: self._kaydir_secim(1))
        self.bind("<Delete>", lambda e: self.secili is not None and self.silince(self.secili))
        tema.dinle(lambda t: self._ciz())

    def guncelle(self, ogeler: List[Tuple[str, str]], secili: Optional[int]) -> None:
        self.ogeler = ogeler
        self.secili = secili if ogeler else None
        self._sinirla()
        self._ciz()

    def _gorunur_yap(self) -> None:
        if self.secili is None:
            return
        y0 = self.secili * self.satir
        h = self.winfo_height()
        if y0 < self.kayma:
            self.kayma = y0
        elif y0 + self.satir > self.kayma + h:
            self.kayma = y0 + self.satir - h

    def _sinirla(self) -> None:
        en_cok = max(0, len(self.ogeler) * self.satir - self.winfo_height())
        self.kayma = min(max(0, self.kayma), en_cok)

    def _tikla(self, olay) -> None:
        self.focus_set()
        i = int((olay.y + self.kayma) // self.satir)
        if 0 <= i < len(self.ogeler) and i != self.secili:
            self.secili = i
            self._ciz()
            self.secince(i)

    def _kaydir_secim(self, yon: int) -> str:
        if not self.ogeler:
            return "break"
        i = 0 if self.secili is None else min(max(0, self.secili + yon), len(self.ogeler) - 1)
        if i != self.secili:
            self.secili = i
            self._gorunur_yap()
            self._ciz()
            self.secince(i)
        return "break"

    def _tekerlek(self, olay) -> str:
        self.kayma -= int(olay.delta / 120) * self.satir
        self._sinirla()
        self._ciz()
        return "break"

    def _kirp(self, s: str, genislik: int) -> str:
        if self.f.measure(s) <= genislik:
            return s
        while s and self.f.measure(s + "…") > genislik:
            s = s[:-1]
        return s + "…"

    def _ciz(self) -> None:
        t = self.tema.t
        self.configure(bg=t["surface_2"], highlightbackground=t["line_strong"],
                       highlightcolor=t["accent_text"])
        self.delete("all")
        g, h = self.winfo_width(), self.winfo_height()
        if not self.ogeler:
            self.create_text(g / 2, h / 2, text=self.bos_metni, fill=t["text_weak"],
                             font=self.f, width=max(10, g - px(32)), justify="center")
            return
        bosluk = px(10)
        for i, (ad, sag) in enumerate(self.ogeler):
            y0 = i * self.satir - self.kayma
            if y0 + self.satir < 0 or y0 > h:
                continue
            orta = y0 + self.satir / 2
            if i == self.secili:
                self.create_rectangle(0, y0, g, y0 + self.satir, fill=t["sel"], width=0)
                self.create_rectangle(0, y0, px(3), y0 + self.satir, fill=t["accent_text"], width=0)
            sag_g = self.fm.measure(sag)
            self.create_text(g - bosluk, orta, text=sag, anchor="e", fill=t["text_weak"], font=self.fm)
            self.create_text(bosluk + px(2), orta, anchor="w", fill=t["text"], font=self.f,
                             text=self._kirp(ad, g - sag_g - 3 * bosluk))
        toplam = len(self.ogeler) * self.satir
        if toplam > h > 0:
            boy = max(px(20), h * h / toplam)
            y = (h - boy) * self.kayma / (toplam - h)
            self.create_rectangle(g - px(3), y, g, y + boy, fill=t["line_strong"], width=0)


class FilmSeridi(tk.Canvas):
    """Progress indicator: perforated film strip, frames exposed as the job advances."""

    def __init__(self, ana, tema: Tema):
        super().__init__(ana, height=px(56), highlightthickness=0, bd=0)
        self.tema = tema
        self._oran = 0.0
        self.bind("<Configure>", lambda e: self._ciz())
        tema.dinle(lambda t: self._ciz())

    @property
    def oran(self) -> float:
        return self._oran

    @oran.setter
    def oran(self, deger: float) -> None:
        self._oran = min(max(deger, 0.0), 1.0)
        self._ciz()

    def _ciz(self) -> None:
        t = self.tema.t
        self.delete("all")
        g = max(self.winfo_width(), 1)
        y = int(self["height"])
        self.configure(bg=t["film"])
        delik, adim, kenar = px(7), px(14), px(5)
        x = px(5)
        while x + delik < g:
            for dy in (kenar, y - kenar - delik):
                self.create_rectangle(x, dy, x + delik, dy + delik, fill=t["film_hole"], width=0)
            x += adim
        ust, alt = kenar * 2 + delik, y - kenar * 2 - delik
        hucre = px(44)
        adet = max(1, (g - px(4)) // hucre)
        dolu = self._oran * adet
        for i in range(adet):
            x0 = px(4) + i * hucre
            x1 = x0 + hucre - px(4)
            self.create_rectangle(x0, ust, x1, alt, fill=t["film_frame"], width=0)
            if i < int(dolu):
                self.create_rectangle(x0, ust, x1, alt, fill=t["film_done"], width=0)
            elif i == int(dolu) and dolu > i:
                self.create_rectangle(x0, ust, x0 + (x1 - x0) * (dolu - i), alt,
                                      fill=t["film_done"], width=0)


class Onizleme(tk.Canvas):
    def __init__(self, ana, tema: Tema):
        super().__init__(ana, highlightthickness=0, bd=0, height=px(190))
        self.tema = tema
        self._goruntu: Optional[np.ndarray] = None
        self._mesaj = ""
        self._foto = None
        self.bind("<Configure>", lambda e: self._ciz())
        tema.dinle(lambda t: self._ciz())

    def goster(self, goruntu: Optional[np.ndarray], mesaj: str = "") -> None:
        self._goruntu, self._mesaj = goruntu, mesaj
        self._ciz()

    def _ciz(self) -> None:
        t = self.tema.t
        self.configure(bg=t["film"])
        self.delete("all")
        g, h = self.winfo_width(), self.winfo_height()
        if g < 4 or h < 4:
            return
        if self._goruntu is None:
            self.create_text(g / 2, h / 2, text=self._mesaj, fill=t["film_done"],
                             font=yazi(), width=g - px(24), justify="center")
            return
        y0, x0 = self._goruntu.shape[:2]
        oran = min(g / x0, h / y0)
        yeni = (max(1, int(x0 * oran)), max(1, int(y0 * oran)))
        kucuk = cv2.resize(self._goruntu, yeni, interpolation=cv2.INTER_AREA)
        ok, png = cv2.imencode(".png", kucuk)
        if not ok:
            return
        self._foto = tk.PhotoImage(data=base64.b64encode(png.tobytes()).decode("ascii"))
        self.create_image(g / 2, h / 2, image=self._foto)


class KaydirmaPaneli(tk.Frame):
    """Panel that scrolls with the wheel when its content does not fit the window."""

    def __init__(self, ana, tema: Tema):
        super().__init__(ana)
        tema.boya(self, bg="surface")
        self.tuval = tema.boya(tk.Canvas(self, highlightthickness=0, bd=0), bg="surface")
        self.tuval.pack(fill="both", expand=True)
        self.ic = tema.boya(tk.Frame(self.tuval), bg="surface")
        self._pencere = self.tuval.create_window(0, 0, window=self.ic, anchor="nw")
        self.ic.bind("<Configure>", lambda e: self._bolge())
        self.tuval.bind("<Configure>", self._boyut)
        # Enter and Leave also fire when moving into child widgets, so the wheel
        # is bound once globally and the cursor position over the panel is checked.
        self.bind_all("<MouseWheel>", self._tekerlek, add="+")

    def _bolge(self) -> None:
        self.tuval.configure(scrollregion=self.tuval.bbox("all"))

    def _boyut(self, olay) -> None:
        self.tuval.itemconfigure(self._pencere, width=olay.width)

    def _tekerlek(self, olay) -> None:
        try:
            altta = self.winfo_containing(olay.x_root, olay.y_root)
        except (KeyError, tk.TclError):
            return
        if altta is None or not str(altta).startswith(str(self)):
            return
        if self.ic.winfo_height() > self.tuval.winfo_height():
            self.tuval.yview_scroll(int(-olay.delta / 120), "units")
