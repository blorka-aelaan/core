# risk.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/risk.py`
- **Açıklama:** risk.py — "bu dosyayı çalıştırmak riskli mi?" öğrenmesi.

Katalog (x/shebang/yol) → özellik → RİSK SINIFI. Sınıflar ÖLÇÜLEBİLİR
kurallardan türetilir, uydurma değil: `stat` ile doğrulanabilir.

    veri     : x=0                       → zaten çalıştırılamaz (veri dosyası)
    dunya    : x=1 ve organizmanın       → kendi yazdığı, kendi dünyasında
              kendi world/ dizininde
    sistem   : x=1 ve /usr,/bin,/sbin,   → sistemin kendi araçları
              /boot,/lib,/etc altında
    kullanici: x=1 ve /home,/opt,/srv,   → kullanıcı alanı
              /root altında

Model: özellik→sınıf frekansı (Laplace) — dizin modeliyle aynı aile,
saf Python, dış bağımlılık yok.

## Sınıflar (Classes)

### Risk

**Ne işe yarar:** Özellik → sınıf frekansı modeli (Laplace yumuşatma).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_risk, uzuv

**Açık metodlar:**
- `ogren`
- `skorlar`
- `tahmin`
- `sirala`
- `karar`
- `save`
- `load`

**Özel metodlar:**
- `__init__`
- `_log`


## Fonksiyonlar (Functions)

### gercek_sinif()

**Ne işe yarar:** Kurallardan türetilen sınıf (eğitim etiketi).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_risk, uzuv

### norm()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_risk, uzuv

### ozellikler()

**Ne işe yarar:** Dosya → özellik listesi (dizin modeliyle aynı sözleşme).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_risk, uzuv

### math_log()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_risk, uzuv
