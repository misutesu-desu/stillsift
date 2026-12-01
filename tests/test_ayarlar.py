import json

from stillsift.ui import ayarlar


def test_reads_settings_saved_under_the_old_name(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    eski = tmp_path / "KareAyirici" / "ayarlar.json"
    eski.parent.mkdir()
    eski.write_text(json.dumps({"tema": "koyu", "mod": "sahne"}), encoding="utf-8")
    yuklenen = ayarlar.yukle()
    assert yuklenen["tema"] == "koyu" and yuklenen["mod"] == "sahne"
    ayarlar.kaydet(yuklenen)
    assert (tmp_path / "Stillsift" / "ayarlar.json").is_file()
