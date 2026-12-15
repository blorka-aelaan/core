# test_aelaan_izleyici.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/test_aelaan_izleyici.py`
- **Açıklama:** aelaan/izleyici.py için testler: envanter, tarama kapsamı, yol normalleştirme.

Çalıştırma (core/ dizininden):
    python3 test_aelaan_izleyici.py
    python3 -m pytest test_aelaan_izleyici.py

## Fonksiyonlar (Functions)

### _ortam()

**Ne işe yarar:** Geçici bir KOK + durum dosyaları kurar; izleyici.KOK'u ona çevirir.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### _beyin()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### _olaylar()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_ilk_tarama_envanteri_doldurur()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_ilk_tarama_ilk_dosyayi_def_olayina_bogmaz()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_bozuk_dosya_envanteri_kirletmez()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_envanter_bos_eski_durum_iyilesir()

**Ne işe yarar:** Dosyalar kayıtlı ama envanter boş (eski beyin.json) -> sonraki taramada dolar.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_degisen_dosyada_def_farki_hesaplanir()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_utf8_olmayan_py_taramayi_dusurmez()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_bozuk_dosya_olayi_her_taramada_tekrarlanmaz()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_dar_tarama_kapsam_disini_silmez()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_kapsam_icinde_gercek_silme_yine_yakalanir()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_gorele_yol_goreli_girdiyi_cwd_ye_gore_cozmez()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_yol_tekrarli_yukleme_kaydetmede_sismez()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_onceden_sismis_yol_kendini_onarir()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_kod_haritasi_yeniden_yuklenince_bulunur()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
