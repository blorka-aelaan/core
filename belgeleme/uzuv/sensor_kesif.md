# sensor_kesif.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/uzuv/sensor_kesif.py`
- **Açıklama:** uzuv/sensor_kesif.py — Donanim Sensor Kesif Motoru

Aelaan'in kendi basina fiziksel sunucudaki donanim sensorlerini
adim adim kesfetmesini, dogrulamasini ve kalici olarak kaydetmesini saglar.

Tum dosya ve dizin isimleri ASCII karakterler arasindadir.

## Sınıflar (Classes)

### SensorKesifMotoru

**Ne işe yarar:** Aelaan'in donanim sensorlerini adim adim kesfetmesini saglayan motor.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: organism

**Açık metodlar:**
- `kesfet`
- `rapor`

**Özel metodlar:**
- `__init__`
- `_asm_kodu_yukle`
- `_oracle_oku`


## Fonksiyonlar (Functions)

### _derle_ve_calistir()

**Ne işe yarar:** ASM kodunu derler, baglar ve gercek CPU'da calistirir.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: organism

### _kaydet_kasaya()

**Ne işe yarar:** Dogrulanmis ASM kodunu uzuv/kaslar/ icine kalici ikili olarak kaydeder.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: organism
