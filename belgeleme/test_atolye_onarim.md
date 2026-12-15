# test_atolye_onarim.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/test_atolye_onarim.py`
- **Açıklama:** Atölye decay → onarım zinciri: içerik kaybı GERİ DÖNÜŞSÜZ olmamalı.

Kök neden (2026-10-21): bozulma (decay) dosyayı "?" ile eziyordu.
`bak`/`guc` "onarım"ı diskten okuyup geri yazıyordu → okunan zaten "?"
idi → onarım SAHTEYDI, gerçek içerik kalıcı olarak yok oluyordu
(13 baytlık "?????????" dosyaları).

Düzeltme: bozulma anında orijinal içerik `.yedek/<ad>` altına alınır;
onarım YEDEKTEN yükler. Yedek yoksa ve içerik "?" ise onarım YAPILMAZ
(uydurma iyileşme yok) — nesne bozuk kalır.

Çalıştırma: python3 test_atolye_onarim.py

## Sınıflar (Classes)

### J

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

**Açık metodlar:**
- `log`


## Fonksiyonlar (Functions)

### kontrol()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### yeni()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
