import pytest

from kare_ayirici.core.zaman import sure_metni, zaman_coz


@pytest.mark.parametrize("metin,beklenen", [
    ("", None),
    ("  ", None),
    ("90", 90),
    ("90,5", 90.5),
    ("1:30", 90),
    ("1:30.5", 90.5),
    ("01:02:03", 3723),
])
def test_zaman_coz(metin, beklenen):
    assert zaman_coz(metin) == beklenen


@pytest.mark.parametrize("metin", ["abc", "1:", ":30", "1:2:3:4", "1:75", "-5"])
def test_zaman_coz_hatali(metin):
    with pytest.raises(ValueError):
        zaman_coz(metin)


def test_sure_metni():
    assert sure_metni(0) == "0:00"
    assert sure_metni(75.4) == "1:15"
    assert sure_metni(3723) == "1:02:03"
