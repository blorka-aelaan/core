# egit_olum.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/egit_olum.py`
- **Açıklama:** egit_olum.py — ölüm nedeni modelini eğit ve DEĞERLENDİR.

  python3 egit_olum.py                 # eğit + ağırlık taraması + hold-out raporu
  python3 egit_olum.py --ornek 300     # ölüm başına daha çok gürültülü gözlem
  python3 egit_olum.py --rapor         # sadece değerlendirme (olum.json oku)

Veri katalogdaki 20 ölüm nedeninden GÜRÜLTÜLÜ gözlemle üretilir
(olum.gozlem_uret: her sinyal `kayip` olasılıkla düşer).

ÖLÇÜM İKİ ŞEYDİR:
  1. KATEGORİ (öğrenilen tek başlık): fiziki/yazilimsal/donanimsal/dis.
     Hold-out, HIÇ GÖRÜLMEMİŞ nedenlerde ölçülür → ezber değil genelleme.
     Baseline = hold-out'un en kalabalık kategorisi (majority).
  2. STRATEJİ (kategoriden TÜRETİLMİŞ): kacin/azalt/sinirla. Tahmin edilen
     kategori → strateji haritası; gerçek strateji katalog etiketi. Baseline
     = hold-out'un en yaygın stratejisi. Strateji başarısı = kategori
     başarısının türetilmiş hali olduğu için AYNI anda raporlanır — ayrıca
     bağımsız bir "önlenebilirlik kafası" ÖLÇÜLMEZ, çünkü o öğrenilebilir
     bir hedef değildi (sinyallerden değil, sebep türünden çıkar).

Bölme AD-AYRİK'tir (egit_risk.py ile aynı): paylaşılan sinyaller
(SIGKILL, bellek, cekirdek, belirti…) sayesinde model ezber değil,
özellik→kategori bağını öğrenir. Bu asıl genelleme testidir.

## Fonksiyonlar (Functions)

### gozlem_seti()

**Ne işe yarar:** Verilen nedenlerden (ad, gozlem) çiftleri üret.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### degerlendir()

**Ne işe yarar:** (kategori-dogru, orani, strateji-dogru, orani, karisimlar).

Strateji: tahmin edilen kategoriden türetilir vs katalog etiketi.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### baseline()

**Ne işe yarar:** Hold-out majority-baseline: `alani` (kategori_of / strateji_of).

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### loo_degerlendir()

**Ne işe yarar:** Leave-one-cause-out: her neden birer birer dışarıda bırakılır.

Tek rastgele bölme (4 neden) aşırı gürültülüdür — hold-out'un kategori
karışımı şansa bağlı. BURADA 20 kat vardır: her kat, 19 nedenden öğrenip
HİÇ GÖRÜLMEMİŞ tek nedeni teşhis eder; sonuçların ortalaması stabil
gerçek genelleme ölçümüdür.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### main()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
