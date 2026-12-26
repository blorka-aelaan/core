# dikkat.py — Dikkat Odaklama Modülü

## Genel Bilgi

`dikkat.py`, organizmanın 48 boyutlu sinyal vektörünün hangi boyutlarının daha çok
ağırlıklı olacağını belirler. Bu, varlığın "ne üzerinde durduğu" hisini verir ve
karar mekanizmasına yön verir.

Dikkat ağırlıkları organizmanın iç durumuna (tehlike, açlık, rahatlama) göre
değişir; bu sayede criticsel durumlarda doğru sinyallere odaklanabilir.

## Sınıf: `DikkatOdagi`

### `__init__(boyut=48)`

| Parametre | Açıklama | Varsayılan |
|-----------|----------|------------|
| `boyut` | Sinyal vektörü boyutu | `noral_beyn.SINYAL_BOYUT` (48) |

### Metot: `guncelle(drives, stim_ust, context="") -> list[float]`

Dönüş: aynı boyutta ağırlıklandırılmış sinyal vektörü.

Ağırlıklandırma kuralları:

| Durum | Ağırlıklanan Boyutlar | Ağırlık |
|-------|----------------------|---------|
| Tehlike / acı > 0.5 / enerji < 30 | `IDX_ENERJI`, `IDX_ACI`, `IDX_TEHLIKE`, `IDX_ACLIK` | 2.2 / 2.2 / 2.2 / 1.4 |
| Açlık (enerji oranı < 0.60 veya açlık > 60) | `IDX_ENERJI`, `IDX_ACLIK`, `IDX_GOREV` | 1.6 / 1.6 / 1.1 |
| Rahatlama | `IDX_SURPRIZ`, `IDX_GOREV`, `IDX_MESAJ_VAR` | 1.4 / 1.3 / 1.2 |

Diğer tüm boyutlar ağırlık 1.0 ile değişmez.

### Özellikler

| Özellik | Açıklama |
|---------|----------|
| `son_odak_indeksleri` | En çok odaklanan 8 boyutun indeksi listesi |
| `agirliklar` | Güncel ağırlık dizisi (48 elemanlı) |

### Metot: `odak_raporu() -> dict`

Son dikkat odaklarının kısa raporunu döndürür:

| Anahtar | Açıklama |
|---------|----------|
| `en_cok_odaklanan` | Ağırlığı 1.0'dan büyük ilk 5 boyut (boyut, ağırlık) |
| `toplam_agirlik` | Tüm ağırlıkların toplamu (yaklaşık 48) |

## Entegrasyon (`organism.py`)

* `__init__()`: `self.dikkat = dkkat_mod.DikkatOdagi()` başlatılır
* `tik_at()`: `_topla_sinyal_ust()` sonrasında `dikkat.guncelle()` çağrılır; döner vektör downstream tüketiciler (karar motoru, teşhis vb.) tarafından kullanılır

## Test Dosyası

`test_dikkat.py` — 6 test (tehlike durumu, açlık durumu, rahatlama durumu, odak indeksleri, rapor, sıfır uyarı)