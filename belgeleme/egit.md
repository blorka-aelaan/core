# egit.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/egit.py`
- **Açıklama:** Egitim hatti - duysal sahte dongude damak egitimi + hold-out rapor.

  python3 egit.py                    # 50000 tadim egit + rapor + damak.json
  python3 egit.py --ornek 200000     # daha derin egitim
  python3 egit.py --rapor            # sadece degerlendirme (damak.json oku)
  python3 egit.py --kurallar x.json  # farkli kural setiyle calis

Dongu duysaldir: her adim bir "gorme + tadim" - isim uretilir (kutu
grameri), damak tahmin eder, ground truth (kural motoru) okunur, guncellenir.
Egitim maliyetsizdir; gercek hayatta secim baskisi olacak.

HOLD-OUT: isimlerin %10'u (crc32(isim) % 10 == 0) HIC egitime girmez;
degerlendirme yalnizca bu bolumden isim uretir. Boylece "gorulmemis isim"
iddiasi seed'e degil, isme baglidir (cakisma imkansiz).

TABANLAR: rapor, ogrenmeyi yalin yontemlerle kiyaslar - global ortalama
tahmini (MAE), rastgele secim (regret), sans duzeyi (top-3).

NOT: bu surumden once egitilmis damak.json tum isimleri gormus olabilir;
durust rakamlar icin yeniden egitin (python3 egit.py).

Kaynak ASCII-only tutulur (dosya yazan araclar Unicode'u bozabiliyor).

## Fonksiyonlar (Functions)

### holdout_mu()

**Ne işe yarar:** Isim hold-out bolumunde mi? (kararli: yalnizca isme bagli)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_egit_ogrenme

### isim_uret()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_egit_ogrenme

### bolumlu_isim()

**Ne işe yarar:** Istenen bolumden (egitim / hold-out) isim uret (red ornekleme).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_egit_ogrenme

### egit()

**Ne işe yarar:** Modeli egit. kaydet=False: diske yazma (test/ablasyon icin).

NOT (2026-10-18): save() zeka.kayit('damak.json') = GERCEK model
dosyasi. Testler kaydet=False vermezse her test kosusu 50000'luk
canli modeli kucuk egitimle cokertir (test_uyku_egit EgitTest,
500 ornek/37 kova ile yakalandi).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_egit_ogrenme

### _tip()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_egit_ogrenme

### degerlendir()

**Ne işe yarar:** Hold-out: egitimde HIC kullanilmamis isimlerde tahmin dogrulugu.

Rapor tekrarlanabilir: damak.sec() global random kullandigi icin
degerlendirme boyunca global durum sabit tohumlanir, sonra geri
yuklenir.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_egit_ogrenme

### rapor_bas()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_egit_ogrenme

### main()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_egit_ogrenme
