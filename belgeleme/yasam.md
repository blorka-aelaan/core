# yasam.py — Yaşam Döngüsü Modülü

## Genel Bilgi

`yasam.py`, organizmanın doğum → yaşlanma → ölüş → üreme döngüsünü yönetir.
Organizma sonsuza dek canlı değildir; iki bağımsız "ölüm" sebebi vardır:

* **enerji_bitisi** — `drives.energy <= 0` (metabolizma ölümlü, geçici — canlanma mümkün)
* **yas_siniri** — `maks_yas_tik` aşıldı (biyolojik ömür, kalıcı — dirilmez)

## Sınıf: `YasamDongusu`

### `__init__(maks_yas_tik=10_000, dogum_tik=0, cocuk_siniri=3)`

| Parametre | Açıklama | Varsayılan |
|-----------|----------|------------|
| `maks_yas_tik` | Yaş sınırı (tik cinsinden) | 10.000 |
| `dogum_tik` | Organizmanın doğduğu tik | 0 |
| `cocuk_siniri` | Maksimum çocuk sayısı | 3 |

### Metotlar

| Metot | Dönüş | Açıklama |
|-------|-------|----------|
| `yas(simdiki_tik)` | `int` | Organizmanın güncel yaşı (tik) |
| `yaslaniyor_mu(simdiki_tik)` | `bool` | Yaş sınırına ulaşıldı mı |
| `ureme_mumkun_mu(drives, simdiki_tik)` | `bool` | Üreme koşulları sağlanıyor muyu |
| `sonuclandi(drives, simdiki_tik)` | `str\|None` | Ölüm sebebi: `"enerji_bitisi"` / `"yas_siniri"` / `None` |
| `kaydet_olum(sebep, simdiki_tik)` | `None` | Ölüm kaydını oluşturur (tek seferlik) |
| `arttir_cocuk()` | `int` | Çocuk sayısını artırır, yeni değeri döner |
| `rapor()` | `dict` | Durum özeti (JSON-serializable) |

### Üreme Koşulları

Tüm şu koşullar aynı anda sağlanmalıdır:

1. `drives.energy > 80.0` (yüksek enerji)
2. `drives.hunger < 30.0` (düşük açlık)
3. `yas > 1000` (erkenleşmiş üreme engeli)
4. `cocuk_sayisi < cocuk_siniri` (sınırına gelinmemiş)

### Üreme Maliyeti

`organism.py`'deki `cocuk_olustur` eylemi, anne organizmasının enerjisinden **40 puan** düşürür.

## Entegrasyon (`organism.py`)

* `__init__()`: `cfg["yasam"]` bölümünden `maks_tik` ve `cocuk_siniri` okunur
* `tik_at()`: `drives.tick()`'ten sonra yaş kontrolü yapılır; yaş sınırına gelirse kalıcı ölüm (`return False`)
* `_status()`: `yas` ve `yasam.rapor()` alanları eklendi
* `cocuk_olustur` eylemi: üreme koşulları + kopru veto kontrolü ile yönetilir

## Yapılandırma Örneği (`body.json`)

```json
{
  "yasam": {
    "maks_tik": 10000,
    "cocuk_siniri": 3
  }
}
```

## Test Dosyası

`test_yasam.py` — 8 test (yaş hesaplama, yaşlanma sınırı, üreme koşulları, ölüm sebebi, tek-seferlik ölüm kaydı, çocuk sayacı, rapor)