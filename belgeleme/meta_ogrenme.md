# meta_ogrenme.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/meta_ogrenme.py`
- **Açıklama:** meta_ogrenme.py — Öğrenmeyi Öğrenme (Meta-Learning) organi.

Organizmaya kendi hiperparametrelerini (öğrenme hızı lr ve keşif oranı
epsilon) kendi ayarlama yeteneği verir.

Sabit lr=0.1 her fazda optimal değildir:
  · tehlike (düşük enerji / yüksek açlık / acı) → kararlılık gerektirir,
    düşük lr, düşük epsilon (riflenen davranış)
  · açlık → öğrenmeyi agresifleştir
  · rahatlama → konsolidasyon, lr'u yavaşlat, epsilon'ı indir

Ödül trendi negatifse (performans düşüyor) organizma daha çok keşfetmeye
ve agresif öğrenmeye geçer; pozitifse yavaşlar ve kazanılanı pekiştirir.

Her bağlam (tehlike / açlık / rahatlama / uyku) için ayrı ayrı ödül penceresi
tutulur, böylece aynı lr her zaman değil, o anki iç durum için uygun lr
kullanılır.

Geliştirmeler (2026-10-26):
  · EMA (exponential moving average) tabanlı trend: 50/50 pencere yerine
    son iki ödül arasındaki farkın EMA'sı alınır → gürültülü tek tik'ler
    trendleri daha az yanıltır.
  · Volatilite dampening: trend işarı sık değişiyorsa / çok yüksekse
    lr/epsilon değişiklikleri yavaşlatılır (1.0'a doğru çekilir).
  · Meta-bellek: her bağlam için başarılı lr/epsilon çarpanları hatırlanır;
    aynı bağlam tekrarlandığında önceki deneyimle başlangıç noktası seçilir.
  · Tek denetleyici prensibi: meta_ogrenme brain.lr'i / brain.epsilon'ı doğrudan
    set etmez, yalnızca `meta_lr_carpan` / `meta_eps_carpan` çarpanlarını
    yazar. Gerçek çarpım `brain.update_dynamic_params(drives)` içinde
    (temel durum duyarlı lr/ε ile) uygulanır. İki denetleyici aynı değeri
    yazıp ezer.

Entegrasyon: main.py'deki her `mind.learn()` çağrısından sonra
`meta.guncelle(odul, drives, tik)` çağrılır. Bu, `brain.meta_lr_carpan` ve
`brain.meta_eps_carpan`'ı günceller; `decide()` ve sonraki `learn()`
bu yeni değerleri `update_dynamic_params` üzerinden kullanır.

## Sınıflar (Classes)

### MetaOgrenme

**Ne işe yarar:** Ödül trendi ve iç bağlama göre lr/epsilon'ı kendisi Tayin eder.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, organism

**Açık metodlar:**
- `transfer`
- `uyku_basla`
- `uyku_bitir`
- `guncelle`
- `hata_kaydi`
- `durum`

**Özel metodlar:**
- `__init__`
- `_baglam`
- `_ayarla`

