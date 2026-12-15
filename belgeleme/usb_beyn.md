# usb_beyn.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/usb_beyn.py`
- **Açıklama:** CORE USB Beyn — USB cihazları için kendi öğrenme modeli.

Her takılan USB cihazı zeka/usb.json üzerinden kalıcı olarak kaydedilir.
Uyku durumunda yeni cihazlar eski verilere eklenir (konsolidasyon).

Kayıt şeması:
{
  "cihazlar": {
    "1-1": {
      "adres": "1-1",
      "vendor": "1d6b",
      "product": "0002",
      "manufacturer": "Linux",
      "product_name": "xHCI",
      "interfaces": "1",
      "gorulenme_sayisi": 1,
      "ilk_gorunme": 1794488761.0,
      "son_gorunme": 1794488761.0,
      "durum": "yeni"
    }
  },
  "toplam_cihaz": 1,
  "yeni_cihaz_sayisi": 0,
  "son_etkinlik": 1794488761.0
}

## Sınıflar (Classes)

### UsbBeyin

**Ne işe yarar:** USB cihaz beyni — her cihazı bir kayıt olarak öğrenir ve hatırlar.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: organism

**Açık metodlar:**
- `save`
- `learn`
- `durum_raporu`

**Özel metodlar:**
- `__init__`
- `_yukle`

