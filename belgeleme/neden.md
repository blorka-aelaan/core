# neden.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/neden.py`
- **Açıklama:** neden.py — karar neden/kanıt üretimi.

Organizmanın 'neden bu eylemi seçti?' sorusuna cevap veren
açıklama motoru. Her tikte decide() sonrası çağrılır ve şu bilgiler
journal'a 'kind: neden' olarak yazilir:

  * Seçilen eylem ve güven skoru
  * Hangi özelliklerin ne kadar etkili olduğu (özellik katkısı)
  * Geçmişteki benzer deneyimler (aynı stimül-eylem çifti)
  * Beklenen ödül (dusunme modelinden)
  * Tehlike tahmini (dusunme modelinden)

## Sınıflar (Classes)

### NedenUretici

**Ne işe yarar:** Karar açıklama üretir.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: organism

**Açık metodlar:**
- `ozellik_katkisi`
- `gecmis_deneyim`
- `uret`

**Özel metodlar:**
- `__init__`

