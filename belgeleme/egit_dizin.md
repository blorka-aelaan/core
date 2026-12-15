# egit_dizin.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/egit_dizin.py`
- **Açıklama:** Dizin modelini eğit ve DEĞERLENDİR — katalogdan kendini eğiten öğrenme.

  python3 egit_dizin.py                # dünya kataloğundan eğit + rapor
  python3 egit_dizin.py --kaynak       # sınıf = kaynak kökü (/etc, /usr/...)
  python3 egit_dizin.py --katalog yol  # başka katalog

Rapor iki şeyi ölçer:
  1) sınıflandırma doğruluğu (boyut kovası veya kaynak kökü)
  2) FAYDALILIK: verilen bir dosya adı için en olası kaynak kökü gerçekte
     o dosyayı içeriyor mu (top-1 / top-3) → arama ekonomisinin değeri

## Fonksiyonlar (Functions)

### satirlari_oku()

**Ne işe yarar:** Katalog satırları: önce SQLite (tek gerçek kaynak), yoksa JSONL.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### degerlendir()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### faydalilik()

**Ne işe yarar:** top-1 / top-3: tahmin edilen kaynak gerçekte dosyayı içeriyor mu?

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### temel_cizgi()

**Ne işe yarar:** Baskın sınıfı hep seçen "sağır" modelin doğruluğu.

Neden şart: tek sınıflı bir katalogda model %100 "başarılı" görünür
ama hiçbir şey öğrenmemiştir (05.10'da risk modelinde yaşandı).
Gerçek doğruluk ancak bu çizginin ÜSTÜNDEYSE anlamlıdır.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### main()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
