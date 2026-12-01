# Stillsift

[Site](https://misutesu.com/stillsift/) · [İndir](../../releases/latest) · [English](README.md)

Videoyu karelerine ayırıp bir klasöre yazan Windows uygulaması. Her kareyi almak zorunda değilsin: saniyede belli sayıda kare, toplamda belli sayıda kare ya da her sahneden bir kare seçebilirsin. Bulanık ve birbirinin aynısı kareleri atlayabilir, her aralıktan en net kareyi seçtirebilirsin.

Her şey bilgisayarında çalışır. Video hiçbir yere yüklenmez.

## İndir

[Releases](../../releases/latest) sayfasından `Stillsift.exe` dosyasını indirip çalıştır. Kurulum gerekmez.

Windows SmartScreen imzasız uygulamalarda uyarı gösterebilir. Ek bilgi, ardından Yine de çalıştır ile açılır.

## Ne yapabilir

- Birden çok videoyu sıraya koyup tek seferde işler. Videoları pencereye sürükleyip bırakabilirsin.
- Başlangıç ve bitiş zamanı vererek videonun yalnızca bir bölümünü işler.
- Seçim modları:
  - **Hepsi:** her kare.
  - **Her N karede:** örneğin her 10 karede bir.
  - **Saniyede N:** videonun kare hızından bağımsız, örneğin saniyede 2 kare.
  - **Toplam N:** aralığı N eşit parçaya böler, her parçadan bir kare alır.
  - **Sahne değişiminde:** görüntü belirgin değişince yeni sahne sayar, her sahneden bir kare alır.
- **Her aralığın en net karesi:** tam o anki kare yerine, o aralıktaki en keskin kareyi alır. Veri seti ve fotogrametri için kullanışlı.
- **Bulanık kareleri atla:** netlik puanı eşiğin altındaki kareleri yazmaz. Seçilen videonun ortanca netliği önizlemenin altında görünür, eşiği ona göre ayarlayabilirsin.
- **Benzer kareleri atla:** bir önceki yazılan kareye çok benzeyen kareleri yazmaz. Durağan sahnelerde yüzlerce kopya karenin önüne geçer.
- PNG, JPG ya da WebP. İstersen en uzun kenarı küçültür.
- Dosya adı şablonu: `{video}`, `{frame}` kare numarası, `{time}` zaman, `{index}` yazılma sırası. Örnek: `{video}_{time}` ile `tatil_00-01-04-920.png`.
- Her kare için dosya adı, kare numarası, zaman ve netlik puanını `_frames.csv` dosyasına yazar.
- Seçilen karelerden `_contact_sheet.jpg` adında tek bir ızgara görseli oluşturur.
- Arayüz varsayılan olarak İngilizce, sağ üstten Türkçeye geçilir. Açık ve koyu tema var, ayarlar bir sonraki açılışta hatırlanır.

Kareler varsayılan olarak videonun yanındaki `videoadı_frames` klasörüne yazılır. Kayıt bölümünden başka bir ana klasör seçebilirsin.

## Netlik ve benzerlik nasıl ölçülüyor

Netlik puanı, karenin 640 piksel genişliğe küçültülmüş gri halinin Laplace varyansıdır. Keskin kenarlı karelerde yüksek, bulanık karelerde düşük çıkar. Puan videonun içeriğine bağlıdır, sabit bir doğru eşik yoktur. Bu yüzden uygulama seçilen videodan 12 kare örnekleyip ortanca puanı gösterir.

Benzerlik için her karenin 64 bitlik fark özeti çıkarılır. İki özet arasında kaç bit farklı olduğu, karelerin ne kadar farklı olduğunu gösterir. Varsayılan 6, neredeyse aynı kareleri atlar. Sayıyı büyüttükçe daha az benzeyen kareler de atlanır.

## Kaynaktan çalıştır

Python 3.9 ya da daha yenisi gerekir.

```
git clone https://github.com/misutesu-desu/stillsift
cd stillsift
pip install ".[dnd]"
stillsift
```

Kurmadan denemek için `pip install opencv-python-headless numpy tkinterdnd2` ve ardından `python calistir.py`.

## Testler

```
pip install ".[test,dnd]"
pytest
```

## Exe derleme

```
pip install ".[build]"
python tools/derle.py
```

Çıktı `dist/Stillsift.exe`. `v1.2.0` gibi bir etiket gönderildiğinde GitHub Actions aynı derlemeyi yapar ve exe'yi sürüme ekler. Etiket, `src/stillsift/__init__.py` içindeki sürüm numarasıyla aynı olmalı.

## Destek

Stillsift ücretsiz ve öyle kalacak. Saatlerce video taramaktan kurtardıysa [GitHub Sponsors](https://github.com/sponsors/misutesu-desu) üzerinden destek olmak, bakımının sürmesine en çok katkı veren şey. Hata bildirimleri ve öneriler için [Issues](../../issues) da açık.

## Lisans

MIT
