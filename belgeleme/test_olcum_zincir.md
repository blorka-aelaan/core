# test_olcum_zincir.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/test_olcum_zincir.py`
- **Açıklama:** olcum_zincir --karsilastir denetim sagligi.

Iki bug birden yakalandi (2026-10-18):
  1. TABAN okumasi: olcum_zincir_taban.json metrikleri "tip" altinda;
     eski kod yalnizca duz formu arayinca TUM tip karsilastirmalari
     sessizce atlanir, arac her kosulda "belirgin fark yok" basardi.
  2. Pencere uyumsuzlugu: taban son-60000 kayitta olculmusken arac tum
     jurnalle karsilastiriyordu — eski patolojili donem bugu eziyor,
     sahte "regresyon" cikiyordu. Simdi --karsilastir pencereyi tabana
     esitliyor.

## Fonksiyonlar (Functions)

### _sozluk()

**Ne işe yarar:** --taban ile yazilan dosya bicimi ("tip" altinda metrikler).

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### _sade()

**Ne işe yarar:** Olculen sozluk (tip metrikleri dolu).

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### _sessiz()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_dosya_tabani_tip_okunur()

**Ne işe yarar:** 'tip' sarili dosya tabaninda metrikler gorulur (eski: atlanirdi).

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_esitlikte_fark_yok()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_duz_eski_taban_hala_calisir()

**Ne işe yarar:** Eski sabit TABAN bicimi (duz, 'kayit_sayisi') da okunmali.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_pencere_esitleme()

**Ne işe yarar:** --karsilastir, taban penceresine gore son-N'e sinirlanmali.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
