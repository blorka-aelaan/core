# reward.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/reward.py`
- **Açıklama:** CORE reward — merkezi, yapılandırılabilir bileşik ödül hesaplayıcısı.

Tüm ödül bileşenleri tek sınıfın altında toplanır, main.py'den ayrıştırılır,
test edilebilir ve yapılandırılabilir hale getirilir.

Bileşenler:
  * sistem ödülü: gain − cost + veto + relief + merak + novel + yaşam_isteği_etkisi
  * acı & kurtuluş: pain_penalty, relief_bonus
  * üst-beyin ödülü: komut-amacı-hizalı bonus/ceza ([-1, +1] aralığına kırpılır)
  * dışsal geri bildirim: dışsal geri bildirim ödülü
  * donanım sensör keşif: fiziksel sensör keşif ödülü
  * öz-hedef / plan: plan adımı ve hedef tamamlanma ödülü

## Yeni Özellikler (2026-12-22)

### Yaşam İsteği Entegrasyonu

`drives.yasam_istegi_degeri` (0..1) sistem ödülünü modüle eder:

- Yaşam isteği düşükse ödül azalır (hayatta kalma odaklı davranış)
- Yaşam isteği yüksekse ödül korunur/artar (keşfe daha açık)
- Çarpan aralığı: `W_YASAM_ISTEGI_MIN_CARPAN` (0.5) .. 1.5
- Formül: `carpan = 0.5 + yasam_istegi * 0.5`

### Sistem Ödül Normalizasyonu

Sistem ödülü hesaplandıktan sonra `[-5, 5]` aralığına kırpılır. Bu, üst beyin
ödülünün `[-1, 1]` aralığında olduğu için sistem ödülü de aynı ölçekte
tutulur.

### Girdi Doğrulama

`_validate_inputs()` metodu tüm sayısal girdileri doğrular:

- Tüm değerler sonlu bir sayı olmalı
- `gain`, `cost`, `relief_done`, `pain_penalty` negatif olamaz

### Kümülatif Ödül Takibi (EMA)

`hesapla()` çağrıldığında ödül `odul_gecmisi` listesine eklenir ve EMA
(exponential moving average) hesaplanır:

- `ema_odul = EMA_ALFA * toplam + (1 - EMA_ALFA) * ema_odul`
- `EMA_ALFA = 0.10`
- `ODUL_GECMISI_MAX = 500` (son 500 ödül saklanır)

## Sınıflar (Classes)

### OdulHesaplayici

**Ne işe yarar:** Merkezi ödül hesaplayıcısı.

Her bileşenin ağırlığı yapılandırılabilir. Tüm metodlar pure fonksiyon
gibidir — dış durum değiştirmez, sadece hesaplar ve döndürür.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, organism, test_learning_quality, test_reward

**Açık metodlar:**
- `sistem_odulu`
- `dis_geribildirim_odulu`
- `aci_ve_kurtulus`
- `ust_beyn_odulu`
- `sensor_keşif_odulu`
- `hesapla`

**Özel metodlar:**
- `__init__`
- `_yukle_agirliklar`
- `_yenilik_odulu`
- `_dogrulanmis_komut_odulu`
- `_validate_inputs`

**Özellikler:**
- `odul_gecmisi`: Son 500 ödülün listesi
- `ema_odul`: Üstel ortalama ödül değeri

## Fonksiyonlar (Functions)

### _as_float()

**Ne işe yarar:** Güvenli float dönüşümü: Any türünden gelen değeri float'a çevirir.

body.json / res sözlüklerindeki değerler Any olarak gelir; bu yardımcı
Pylance'ın float(Any) tür hatasını önler ve bozuk değerleri default'a düşürür.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, organism, test_learning_quality, test_reward

### get_hesaplayici()

**Ne işe yarar:** Ödül hesaplayıcısı örneği döndürür.

cfg verildiğinde her seferinde yeni bir örnek oluşturulur (farklı
yapılandırmaların aynı anda kullanılabilmesi için). cfg verilmezse
önbellekli varsayılan örnek döndürülür.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, organism, test_learning_quality, test_reward

### odul_hesapla()

**Ne işe yarar:** Hızlı çağrı: tek float ödül döndürür.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, organism, test_learning_quality, test_reward
