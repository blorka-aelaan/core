# test_asm_arama.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/uzuv/test_asm_arama.py`
- **Açıklama:** ASM beam search iyileştirmeleri için testler.

Kapsam:
  1. Yoğun skor + durum imzası (Emulator.score_yogun) sözleşmesi
  2. Davranışsal tekrar budaması güvenliği (_dedup_uygun)
  3. Seviyenin son uzunluğunun da kontrol edilmesi (`<=` düzeltmesi)
  4. Kernighan x & (x-1): yalnızca rax hedefli, rbx geri konmalı (4 komut)

## Fonksiyonlar (Functions)

### _ogrenici()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### _op()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_score_yogun_sozlesmesi()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_dedup_imzasi_ve_guvenligi()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_seviye_sonu_uzunlugu_kontrol_ediliyor()

**Ne işe yarar:** Seviye tavanı 2 iken 2 komutluk çözüm bulunabilmeli (eski `<` bunu kaçırıyordu).

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_kernighan_sadece_rax_hedefli()

**Ne işe yarar:** x & (x-1); rbx geri konmalı => ara değeri olan 4 komutluk program.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
