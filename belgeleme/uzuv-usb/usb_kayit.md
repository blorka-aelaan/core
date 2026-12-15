# usb_kayit.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/uzuv-usb/usb_kayit.py`
- **Açıklama:** uzuv-usb — organizmanın USB cihazlarını öğrenme organı.

CORE, bu bilgisayara takılan USB cihazlarını kernel seviyesinde
(/sys/bus/usb/devices) algılar ve bu kayit dosyasina yazar.
Bu sayede organizma cihaz laidini hatirlayabilir, tekrar takilan
cihazlari taniyabilir ve uzerinden ogrenebilir.

Klasik "uzuv" (Assembly) organi gibi, burada da orgamsal bir
ogrenme döngüsü var: algila -> kaydet -> karsilastir -> ogren.

## Fonksiyonlar (Functions)

### _sinif_ismi()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### usb_cihaz_kaydet()

**Ne işe yarar:** Algılanan USB cihazlarını kayit dosyasına yazar.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### usb_cihazlari_oku()

**Ne işe yarar:** Son N USB cihaz kaydını okur.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### onbelli_cihaz_ekle()

**Ne işe yarar:** Organizmanın önceden bildiği bir USB cihazını kaydeder.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### onbelli_cihaz_bul()

**Ne işe yarar:** Bilinmeyen bir cihaz daha önce kaydedilmiş mi?

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### cihaz_karsilastir()

**Ne işe yarar:** Yeni bir cihazın daha önce görülüp görülmediğini kontrol eder.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
