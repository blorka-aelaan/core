# test_merak.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/test_merak.py`
- **Açıklama:** S3: merak (R_merak) ayrı öğrenme hızı (lr_merak = lr * 1.5).

R_merak > 0 olduğunda organizmanın "bilmiyorum ama deneyeyim"
keşif eylemi kalıcılaşır; aynı ödül ile r_merak=0'dan farklı (1.5×)
ağırlık güncellemesi yapılır.

## Fonksiyonlar (Functions)

### test_merak_hizi()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_merak_sifir_aynidir()

**Ne işe yarar:** r_merak=0 varsayılanla eski davranış bozulmamalı.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_merak_negatif_aynidir()

**Ne işe yarar:** r_merak <= 0 ise normal lr kullanılır.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
