# test_stres.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/test_stres.py`
- **Açıklama:** Stres testi: coklu tik, rastgele ogrenme, bellek sinirlari ve determinizm.

Kontroller:
 1) working_memory asla working_max'i gecmez
 2) episodic deque maxlen'i saygilir
 3) AGIRLIK_TAVAN kirmasi: buyuk odullerin weight'i tavanlarda kalir
 4) usage, (ozellik x eylem) uzayi ile sinirli (sonsuz buyumaz)
 5) Drives homeostaz her zaman 0..1 arasinda
 6) Ayni seed + ayni olay dizisi -> tamamen ayni durum (deterministik replay)
 7) Farkli seed farkli yolculuk olusturur
Calistirma: python3 test_stres.py

## Fonksiyonlar (Functions)

### kontrol()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### seri_no()

**Ne işe yarar:** Ayni seed ile calistirilan tek stres senaryosu; son durum dondurulur.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
