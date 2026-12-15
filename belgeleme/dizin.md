# dizin.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/dizin.py`
- **Açıklama:** Dizin modeli — katalogdan kendini eğiten dünya bilgisi.

envanter/dosyalar.jsonl'deki HER DOSYA satırı kendi etiketini taşır:
ad → boyut kovası (küçük/orta/büyük) ve → kaynak kökü (/usr/share/doc,
/etc ...). Dış etiket yoktur: saf kendinden gözetimli öğrenme.

Ne işe yarar: "büyük dosya arıyorum" ya da "X adlı bir dosya nerede
olur?" sorusuna OLASILIK döndürür → `find /` yerine akıllı daraltma,
yani arama ekonomisi (daha az CPU → kaynak cezasıyla birleşir).

Saf Python: özellik frekansı + Laplace yumuşatması. Kayıt: dizin.json.

## Sınıflar (Classes)

### Dizin

**Ne işe yarar:** Sınıf frekansı modeli (Laplace): ozellik → sinif sayacı.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_dizin, gorev

**Açık metodlar:**
- `klonla`
- `ogren`
- `tahmin`
- `sirala`
- `save`
- `load`

**Özel metodlar:**
- `__init__`
- `_log_olasilik`


## Fonksiyonlar (Functions)

### boyut_kovasi()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_dizin, gorev

### ozellikler()

**Ne işe yarar:** Dosya adından çıkan basit, yorumlanabilir özellikler.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_dizin, gorev

### kaynak_koku()

**Ne işe yarar:** Sınıf = arama için ANLAMLI aile: '/etc' ve '/usr/share' gibi.

Veriye baktık: /etc altındaki her klasör ayrı sınıf olsaydı model
'hangi klasör' tahmin etmeye çalışır (işe yaramaz, %50). Oysa
arama ekonomisi için 'hangi AİLE' bilgisi yeter: /usr altında
ağaç derindir (2 bileşen), /etc sığdır (1 bileşen).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_dizin, gorev

### egit()

**Ne işe yarar:** katalogdan eğit → (model, egitim satırları listesi).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_dizin, gorev
