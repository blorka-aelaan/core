# esdeger_genel.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/uzuv/esdeger_genel.py`
- **Açıklama:** esdeger.py'nin genel hâli: Seviye 1-2 (yazmaç + bayrak + bellek) — PROTOTİP.

Durum (örnek başına): yazmaçlar [+ ZF/CF/OF] [+ bellek verisi + dokunulan adresler].
Bayrak ve bellek yalnızca GÖREV ÇIKTISINDA gerekiyorsa (bellek: ayrıca bellek komutları
aramaya dahilse) izlenir; aksi halde atılır -> hem hızlanır hem tekilleştirme güçlenir.
Aynı durum vektörünü üreten programlardan yalnızca ilki tutulur (davranışsal denklik).
Not: tekilleştirme kümesi durum vektörünün hash'ini saklar (64 bit; çakışma ihtimali ihmal edilebilir).

## Sınıflar (Classes)

### Problem

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_esdeger_genel

**Açık metodlar:**
- `ornek_uygula`
- `uygula`
- `uygula_hizli`
- `ornek_tut`
- `tutuyor`

**Özel metodlar:**
- `__init__`


## Fonksiyonlar (Functions)

### _coz_faz()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_esdeger_genel

### coz_genel()

**Ne işe yarar:** Önce bellek komutsuz (bellek gerekmiyorsa), sonra bellek komutlarıyla arar.

kabul(program_ops) -> bool : eğitime tutan adayı ek olarak sınar (ör. gizli örnekler).
Döner: {"program": [OP...] | None, "derinlik", "faz", "katman_boyut", "degerlendirme", "sure", ...}

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_esdeger_genel
