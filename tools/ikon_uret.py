"""Uygulama ikonunu çizer: delikli film şeridinde kalemle işaretlenmiş bir kare.

Kullanım: python tools/ikon_uret.py
Pillow gerekir. Çıktı src/kare_ayirici/assets/ altına yazılır.
"""

from pathlib import Path

from PIL import Image, ImageDraw

FILM = (42, 31, 23)
DELIK = (238, 231, 219)
KARE = (227, 184, 102)
KALEM = (168, 36, 28)

HEDEF = Path(__file__).resolve().parents[1] / "src" / "kare_ayirici" / "assets"


def ciz(boyut: int = 1024) -> Image.Image:
    g = Image.new("RGBA", (boyut, boyut), (0, 0, 0, 0))
    d = ImageDraw.Draw(g)
    b = boyut / 16
    d.rectangle([0, b * 1.5, boyut, boyut - b * 1.5], fill=FILM)
    x = b * 0.6
    while x + b < boyut:
        d.rectangle([x, b * 2.2, x + b * 0.9, b * 3.1], fill=DELIK)
        d.rectangle([x, boyut - b * 3.1, x + b * 0.9, boyut - b * 2.2], fill=DELIK)
        x += b * 1.6
    d.rectangle([b * 3, b * 4, boyut - b * 3, boyut - b * 4], fill=KARE)
    kalinlik = int(b * 0.7)
    d.rectangle([b * 2.2, b * 3.3, boyut - b * 2.2, boyut - b * 3.3], outline=KALEM, width=kalinlik)
    return g


def main() -> None:
    HEDEF.mkdir(parents=True, exist_ok=True)
    buyuk = ciz()
    buyuk.resize((256, 256), Image.LANCZOS).save(HEDEF / "ikon.png")
    buyuk.save(HEDEF / "ikon.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print(HEDEF)


if __name__ == "__main__":
    main()
