# test_beyin_kalici.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/test_beyin_kalici.py`
- **Açıklama:** Beyin kalıcılığı + dinamik öğrenme parametreleri regresyon testi.

Kontroller:
1) brain.json'a bağlantılar + episodic + usage yazılır
2) load() bunların HEPSİNİ geri yükler (kayıp yok)
3) Tekrarlanan load() deterministiktir (kayıt kopyalanmaz)
4) Bozuk/eksik alanlar doğuşu iptal etmez (eski brain.json uyumu)
5) Drives.pain GERÇEK metodu ile update_dynamic_params çalışır
   (düşük enerji → epsilon düşer, lr düşer)
6) Düz sayı pain (test sahtesi) de kabul edilir
7) Eksik dosya / bozuk JSON load()u çökertmez

Çalıştırma: python3 test_beyin_kalici.py

## Sınıflar (Classes)

### _DuzPain

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)


## Fonksiyonlar (Functions)

### kontrol()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### gecici_yol()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
