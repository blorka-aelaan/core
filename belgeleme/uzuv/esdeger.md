# esdeger.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/uzuv/esdeger.py`
- **Açıklama:** Davranışsal denklik (observational equivalence) ile BFS program sentezi — PROTOTİP.

Fikir: aynı eğitim girdilerinde aynı (rax, rbx) durum vektörünü üreten iki program,
sonraki her komutta aynı davranır (Seviye 1 komutları yalnızca bu iki yazmacı
okuyup yazar, bayrak/bellek yok). Bu yüzden her durum vektöründen yalnızca ilk
(en kısa) programı tutmak aramayı kayıpsız budar.

Kaynak komut fonksiyonları asm_ogren.OPS'tan gelir (anlamsal sapma olmasın diye).

## Fonksiyonlar (Functions)

### seviye_ops()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_esdeger

### _baslangic()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_esdeger

### _hedef()

**Ne işe yarar:** Beklenen çıktı: örnek başına {kayıt_indeksi: değer}; None ise görev uygun değil.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_esdeger

### _uygula()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_esdeger

### _tutuyor()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_esdeger

### coz()

**Ne işe yarar:** BFS + durum tekilleştirme. En kısa eğitim-tutarlı programı (ve alternatifleri) arar.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_esdeger

### secret_ile_sec()

**Ne işe yarar:** Eğitim-tutarlı adaylardan, gizli örneklerde de tutan ilkini (kod satırları) döndürür.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_esdeger
