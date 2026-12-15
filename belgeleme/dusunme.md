# dusunme.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/dusunme.py`
- **Açıklama:** dusunme.py — deneyimlerden tek-adımlı ödül tahmini.

Her eylemden sonraki gerçek ödülü kaydeder; benzer durumlarda aday
eylemlerin beklenen ödülünü tahmin eder. Tahminler yalnızca tanılama ve
ölçüm için kullanılır; canlı kararları değiştirmez.

## Sınıflar (Classes)

### Dusunme

**Ne işe yarar:** Bağlam/eylem başına ödül ortalaması tutan açıklanabilir model.

Yeni (Faz 4): durum geçiş takibi (Markov zinciri).
(onceki_context, eylem) çiftinden sonraki context'in dağılımını
kaydeder; bu sayede bir eylemin sonraki durumu tehlikeli mi tahmin
edilebilir.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, test_learning_quality

**Açık metodlar:**
- `baglam_anahtari`
- `observe`
- `observe_gecis`
- `tahmin`
- `tahmin_sonraki_sinyal`
- `tehlike_tahmini`
- `guven`
- `dusun_ve_sec`
- `save`
- `load`

**Özel metodlar:**
- `__init__`
- `_sinirla`
- `_ekle`

