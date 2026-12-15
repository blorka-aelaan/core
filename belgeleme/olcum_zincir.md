# olcum_zincir.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/olcum_zincir.py`
- **Açıklama:** olcum_zincir.py — zincir ogrenme olcum araci (kalici).

Amaç: zincir hedeflerinde (DOSYA_SAY / SUREC_SAY) ogrenme egilimini
sayisal olarak izlemek ve 5-asamali plan (kesif havuzu, recent sifirlama,
aile jetonu, konsolidasyon) oncesi/sonrasi karsilastirmayi mumkun kilmak.

Teşhis (2026-10-17, salt-okunur /tmp betikleri) su sonuca vardi:
  · dogru yollar biliniyor (ls->wc %96.9, find->wc %99.8, pgrep->wc %100)
  · wc ilk adim orani %12'de kilitli; wc 1. adimda neredeyse hic kazanmiyor
  · oturumlarin ~%61'i butceyi ayni komutu tekrarlayarak israf ediyor
  · KOK NEDEN: kesif (son_kesif) 1. adimda ogrenilmis aracagirliklere
    bakmaksizin rastgele bir komut seciyor; yanlis 1. adim MALIYET cezasi
    + hedef_deneme artisi uretiyor, wc daha secilmeden duraklama basliyor.

Olçtugumuz sey (her zincir oturumu icin):
  · oturum basarisi (dogru'ya ulasti mi)
  · 1. adim komut karisimi  (kesif kalitesi — bu dusmeli)
  · wc-ilk orani             (patoloji — bu dusmeli)
  · bilinen-yolu payi        (1. adim veri ureten adim mi — bu YUKSELMELI)
  · yol basarilari (adim1->adim2 cifti)  (kredi atamasi — bozulmamali)
  · israf orani              (ayni komutun tekrari — bu dusmeli)

Kullanim:
    python3 olcum_zincir.py                 # tum jurnal + arsiv, rapor bas
    python3 olcum_zincir.py --son 5000      # son 5000 kullan kaydi
    python3 olcum_zincir.py --json cikti.json
    python3 olcum_zincir.py --taban         # mevcut degerleri TABAN olarak
                                            #   olcum_zincir_taban.json'a yaz
    python3 olcum_zincir.py --karsilastir   # tabana gore DELTA bas
Kaynak ASCII-only.

## Fonksiyonlar (Functions)

### _jurnal_dosyalari()

**Ne işe yarar:** Canlı jurnal + arsiv jurnalleri (zaman sirasinda).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_olcum_zincir

### _kullan_kayitlari()

**Ne işe yarar:** kullan kayitlarini (zaman sirasinda) oku. son: son N kayit.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_olcum_zincir

### _oturumlar()

**Ne işe yarar:** Zincir oturumlarini yeniden kur: deneme==1 yeni oturum baslatir.

Donus: [(tip, [(deneme, komut_adi, dogru, odul), ...]), ...]

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_olcum_zincir

### olcum()

**Ne işe yarar:** Tum zincir kayitlarindan olcum sozlugu uret.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_olcum_zincir

### rapor_bas()

**Ne işe yarar:** Olçum sozlugunu okunabilir rapor olarak bas.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_olcum_zincir

### _taban_pencere()

**Ne işe yarar:** Taban sozlugunde karsilastirma penceresi (kayit sayisi) varsa dondur.

--taban ile yazilan olcum sozlugunde "toplam_kayit" pencereyi tasir;
eski sabit TABAN blogunda "kayit_sayisi" vardir (ikisini de kabul et).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_olcum_zincir

### _taban_tip()

**Ne işe yarar:** Taban tip metriklerini al — iki kabul et.

--taban dosyasi olcum sozlugudur, metrikler "tip" altindadir; eski
sabit TABAN blogu duzdur ("DOSYA_SAY" dogrudan ustte). Eski kod yalnizca
duz formu aradigi icin dosya tabaninda TUM tip karsilastirmalari
sessizce atlanir, arac her kosulda "belirgin fark yok" basardi
(2026-10-18: DOSYA_SAY basarisi tabana gore dustu, denetim gormedi).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_olcum_zincir

### taban_karsilastir()

**Ne işe yarar:** Mevcut olcum ile tabani karsilastir, delta bas.

Donus: belirgin fark (|delta| > 0.02) var mi — test/regresyon icin.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_olcum_zincir

### main()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_olcum_zincir
