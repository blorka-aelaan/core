# oz_hedef_olcum.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/oz_hedef_olcum.py`
- **Açıklama:** oz_hedef_olcum.py — Tohum hedeflerin GERÇEK verilerden ilerleme ölçümü (salt okunur).

Bu modül davranışı DEĞİŞTİRMEZ: yalnızca mevcut durum dosyalarını okur ve her tohum hedef
için bir `seviye` (0..1) ve ondan türeyen `puan` (-1..1) üretir. Ölçülemeyen şey için
`None` döner ("ölçülemiyor" "kötü" demek değildir ve kanıt olarak kaydedilmez).

Hedefler iki türdür:
  * itici  (çevre, beden): seviye = yetkinlik/kapsam. Başlangıçta düşüktür; ilerleme beklenir.
  * kısıt  (zarar_verme, bütünlük, dürüstlük): seviye = uyum (1 = ihlal yok).

Kaynaklar (hepsi salt okunur): zeka/ag_cevre.json, uzuv/asm_ogren.json,
zeka/komut_tehlike.json, zeka/ust_beyn.json, zeka/oz_hedef.json, journal.jsonl (kuyruğu),
ag_kapsam.json, PATH dizinleri.

## Sınıflar (Classes)

### HedefOlcumleri

**Ne işe yarar:** Tohum hedeflerin ölçümü. Hata fırlatmaz: ölçüm hatası `puan=None` olur.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_oz_hedef_olcum

**Açık metodlar:**
- `cevre`
- `beden`
- `zarar_verme`
- `durustluk`
- `butunluk`
- `hepsi`

**Özel metodlar:**
- `__init__`
- `_json`
- `_kapsam_ayar`
- `_path_komut_sayisi`
- `_journal_olaylari`


## Fonksiyonlar (Functions)

### _sinirla()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_oz_hedef_olcum

### _sonuc()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_oz_hedef_olcum
