# test_golge_arsiv.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/test_golge_arsiv.py`
- **Açıklama:** golge_log arşivleme + gündüz konsolidasyonu (2026-10-18 denetim maddesi 2-3).

1) journal.arsivle HER jsonl dosyasında çalışır (golge_log da aynı desende):
   arsiv/golge_log_*.jsonl'ye atomik taşır, canlı Kapi.calistir ('a' modu)
   sonraki yazımı yeni dosyada sürdürür → canlıya zarar yok.
2) golge._log_tum() arşiv + canlıyı zaman sırasıyla okur: incele/rapor
   arşivlemeden sonra tarihi görmez.
3) main.py gündüz konsolidasyonu: 500 tikte bir mind.konsolide() →
   brain.konsolide zaten INSTINCTS korur (uyku hattı testi kapsamındaki
   davranış); burada çağrının kendisi + save atomikliği sınanır
   (test_uyku_egit konsolide maddeyi ayrıca kapsar).
4) body.json stage.golge_azami_mb okunur (main.load_config görünürlüğü).

## Fonksiyonlar (Functions)

### test_arsivle_golge_deseni()

**Ne işe yarar:** arsiv/golge_log_*.jsonl taşınır, boş canlı kalır, veri kaybolmaz.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_log_tum_arsiv_ve_canli()

**Ne işe yarar:** _log_tum: arşiv (eski) + canlı (yeni) → kronolojik bütünlük.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_golge_azami_okunur()

**Ne işe yarar:** body.json → stage.golge_azami_mb main tarafında görünür (>0, esnek).    
    

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_gunduz_konsolide_cagrisi()

**Ne işe yarar:** Gündüz ritmi: zayıf bağlantı budanır, INSTINCTS yaşar, save + log.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_arsiv_retansiyon_gun_siniri()

**Ne işe yarar:** Retansiyon: N gunden eski arsiv dosyalari silinir, yeni kalir.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_arsiv_retansiyon_toplam_boyut()

**Ne işe yarar:** Retansiyon: toplam boyut siniri asilirsa en eskiler silinir.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_arsiv_retansiyon_korunacak()

**Ne işe yarar:** Retansiyon: en yeni N dosya (korunacak) hicbir zaman silinmez.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_arsiv_ayarlari_body_json()

**Ne işe yarar:** body.json -> stage retansiyon ayarlari gorunur.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_retansiyon_arsivlemeden_bagimsiz_calisir()

**Ne işe yarar:** Retansiyon tetigi arsivlemeye bagli olmamali (periyodik blok).

Arşiv 2048 MB sınırı, arşivleme olmadan aşılırsa (günlük ~106 MB
üretim → 19 günde aşılır) limit kendiliğinden korunamaz. Periyodik
blok (main.py, 1000 tikte bir) arşivlemeyi beklemez.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_main_periyodik_retansiyon_blogu()

**Ne işe yarar:** Organism retansiyonu main modülüne import etmeden uygulamalı.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
