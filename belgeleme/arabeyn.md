# arabeyn.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/arabeyn.py`
- **Açıklama:** Ara Beyin, bağlı beyinlerden sağlık sinyallerini toplar ve yalnızca değişimleri iletir.

Akış:
  sağlık üreten beyinler → Ara Beyin → (yalnızca değişim) → Üst Beyin

Şu anda organizmanın `mind` beyni bu kanala bağlıdır. Yeni beyinler,
sağlık üretim arayüzünü sağladıkça ayrı ayrı eklenebilir. İlk sinyal,
nötr değerde olsa bile iletilir; aynı puan/sınıf sonraki tiklerde susturulur.
Bellek içi tik geçmişi 4096 kayıtla sınırlıdır.

Kayıt: zeka/arabeyn_sinyalleri.jsonl (isteğe bağlı)

## Sınıflar (Classes)

### AraBeyn

**Ne işe yarar:** Bağlı beyin sağlık sinyallerinin toplayıcı ve delta filtresi katmanı.

**Nerede kullanılır:** `organism.py` ana beyin sağlık güncellemesinde kullanır.

**Açık metodlar:**
- `bagla`
- `guncelle`
- `durum_raporu`

**Özel metodlar:**
- `__init__`

