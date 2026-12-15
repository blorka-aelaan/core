# uyku.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/uyku.py`
- **Açıklama:** uyku - konsolidasyon (evrim) organi.

Yasarken biriken deneyim periyodik olarak modellere geri akar:
  * guvenlik : zeka/guvenlik_veri.jsonl (yasarken verilen sok kararlari)
  * paket    : dpkg durumu (ogretmen disaridan; canli ogrenme korunur)
  * dizin    : world/katalog/katalog.db (kendi tarama sonuclari)
  * uzuv     : uzuv_veri.jsonl (Faz 2 surec verisi, ESIKLI artis)
               + uzuv.jsonl (insan etiket defteri, aninda oncelik)
  * hatira   : journal learn kaydi (stim, action, R) -> beyin replay
               (Asama 4: surec ici deneyim tekrari, ESIKLI BAYT artisi)
  * konsolide: beyin agirlik budamasi (Asama 5: esik alti zayif
               baglantilar surec ici silinir, icguduler korunur)
  * ag       : tarama orneklerinden komut/prosedur verimi ve port-servis
               gozlemlerini ag beynine konsolide eder; yeni tarama yapmaz

Uyku karari objektiftir - kural degil, olcum:
  * guvenlik : veri satir sayisi son egitimden beri ARTTIYSA
  * paket    : /var/lib/dpkg/status degistiyse ya da model bayattiysa
  * dizin    : katalog.db son egitimden beri buyuduyse
  * uzuv     : veri UZUV_ESIK kadar buyuduyse / arsiv dondu ise /
               insan defteri degistiyse (damga)
  * hatira   : jurnal HATIRA_ESIK BAYT buyuduyse / dondu ise / bayattiysa
  * konsolide: damgasiz/verisiz -> yalnizca bayattiysa (periyodik, 6 saat)

Tek uyku = tek egitim (en acil olan). Egitim senkron calisir: organizma
bu sirada "nefesini tutar" (tikler durur) ve uyandiginda daha bilgili
olur. Evrim dongusu: YASA -> deneyim biriktir -> UYU -> model tazelenir.

Basarisiz egitim "yapildi" SAYILMAZ: son basarili zaman/veri/damga
korunur, hata kaydedilir ve ustel geri cekilme uygulanir (10dk, 20dk, ...
en fazla 6 saat). Boylece cokmus bir hat organizmayi surekli dondurmaz.

  python3 uyku.py           # gerekiyorsa tek uyku yap
  python3 uyku.py --zorla   # bayatlik/geri cekilmeyi atla, simdi uyut

Kaynak ASCII-only tutulur (dosya yazan araclar Unicode'u bozabiliyor).

## Sınıflar (Classes)

### Uyku

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, test_uyku_egit

**Açık metodlar:**
- `set_meta`
- `periyot_icin`
- `karar`
- `uyu`
- `save`
- `load`

**Özel metodlar:**
- `__init__`
- `_damga`
- `_journal_damga`
- `_veri_sayisi`
- `_usb_konsolide`
- `_ag_konsolide`
- `_asm_ogren_konsolide`
- `_nn_usb_rüya`
- `_nn_ag_rüya`
- `_stim_to_vektor`
- `_action_to_idx`
- `_nn_ana_rüya`


## Fonksiyonlar (Functions)

### _ad_duzelt()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, test_uyku_egit

### _rapor_satiri()

**Ne işe yarar:** egit_* stdout'undan tek dogruluk satiri (Z2 - olcum kor noktasi):
uyku egitiminin METRIGI journal'a girer; kod/sure degil, dogruluk
tarihsel olur (dogru X/Y | top-1/top-3 | MAE). Bulunamazsa None.
Mock/test stdout'u (str disi) guvenle ele alinir.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, test_uyku_egit
