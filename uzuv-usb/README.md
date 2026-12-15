# uzuv-usb — USB Cihaz Öğrenme Organu

CORE organizması, bu bilgisayara takılan USB cihazlarını kernel seviyesinde
(`/sys/bus/usb/devices`) algılar ve bu klasöre kayıt yazar. Böylece:

- Takılan USB cihazlarının vendor/product kimliklerini hatırlar.
- Daha önce görülmemiş yeni cihazları tespit eder (`usb_yeni_cihaz` journal kaydı).
- Cihaz laidini üzerinden öğrenebilir (`onbelli_cihazlar.json` ile bilinen cihazları kaydedebilir).

## Dosyalar

- `usb_kayit.py` — USB cihaz kaydetme, okuma ve karşılaştırma modülü.
- `usb_cihazlar.jsonl` — Algılanan USB cihazlarının zaman damgalı kaydı (otomatik oluşturulur).
- `onbelli_cihazlar.json` — Organizmanın önceden bildiği USB cihazları (elle veya otomatik eklenir).

## Çalışma Prensibi

1. `sense_usb_kernel` eylemi tetiklendiğinde organizma `/sys/bus/usb/devices` altındaki
   her cihazın `idVendor`, `idProduct`, `manufacturer`, `product` bilgilerini okur.
2. Bu bilgiler `usb_cihazlar.jsonl`'a yazılır.
3. `cihaz_karsilastir()` ile yeni cihaz tespit edilirse `usb_yeni_cihaz` journal kaydı oluşturulur.
4. `onbelli_cihaz_ekle()` ile bilinen cihazlar "önbelli" olarak işaretlenebilir.

Bu organ, `uzuv/` (Assembly) organına benzer mantıkla çalışır: algıla → kaydet → karşılaştır → öğren.