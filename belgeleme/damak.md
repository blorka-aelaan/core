# damak.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/damak.py`
- **Açıklama:** Damak — isim-ödül tahmin organı (eğitilebilir, taşınabilir).

İsimden özellik çıkarır (kategori birleşimi + bucket'lar); her özellik için
toplamalı etki (delta) öğrenir:

    tahmin = global_ortalama + aktif özelliklerin delta ortalaması

Delta'lar (gerçek − tahmin) hatasına göre eğilir (çevrimiçi, saf Python).
Kural özelliklerle temsil edilebilirse hata sıfıra iner; numpy gerekmez.
Kayıt: damak.json (atomik).

  damak = Damak(); damak.load(); damak.tahmin(ozellikler(isim, cfg))

## Sınıflar (Classes)

### Damak

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit, main, organism, test_egit_ogrenme

**Açık metodlar:**
- `ogren`
- `tahmin`
- `sec`
- `save`
- `load`

**Özel metodlar:**
- `__init__`


## Fonksiyonlar (Functions)

### ozellikler()

**Ne işe yarar:** İsim → özellik anahtarları (kategori birleşimi + bucket'lar).

path verilirse **derinlik** özelliği de eklenir (kutular düzeni):
derin klasör = büyük ödül bilgisi böyle öğrenilir.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit, main, organism, test_egit_ogrenme
