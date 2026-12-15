# atolye.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/atolye.py`
- **Açıklama:** CORE atolye — organizmanın YAZILABİLİR kum havuzu (Sahne 0: substrate).

Burada organizma kendi dünyasını GERÇEKTEN kurar: nesne yaratır, taşır,
okur, siler. Eylemlerin kalıcı sonucu var — kota (kıtlık) ve bozulma
(decay: bakılmayan nesne bozulur). Dünya, bizim enumerate etmediğimiz
durumları üretebilir (aşırı üretim → kotaya çarpma → değerli nesne silme
ikilemi gibi). Bu, 3. sütunun (karmaşık-sonuçlu dünya) çekirdeği.

Sahne 0 substrate: atölye var, dokunulabilir, evrilir (bozulma), ve basit
bir dünya modeli TAHMİN edip sürprizi (prediction error) ölçer.
Sahne 1 (merak ödülü): eylemin dünya modeline yaşattığı sürpriz öz-ödül
(intrinsic reward) olur — ama sürpriz |Δ − E[Δ|eylem]|: eylemin KENDİ
beklenen değişiminden sapma (eylem-koşullu öğrenilmiş tahmin). Dünya'nın
değişimi değil, BEKLENMEYEN değişimi ödüllendirilir: her yarat "+1 adet"
ürettiği için tekrarlanabilir eylem sürpriz üretmez (ödül tarlası kapalı).
Sahne 2 (araç-kompozisyonu): `kur` iki nesneyi birleştirir → araç doğar;
araç tek eylemde kuvveti kadar iş yapar (`guc` = toplu onarım), yorulur,
tükenir. Kurallar tablo değil kompozisyon cebri: kuvvet = malzeme (bayt/64),
seviye = en derin parça + 1 (araçtan araç olur). Organizma bu ekonomiyi
merak sinyaliyle keşfeder; asıl kazanç enerji tasarrufudur (N onarım → 1
eylem), ödül değil — merak hâlâ sürprizden, tavanlı.

Sahne 2b (sayım-tabanlı keşif): ablasyon ölçümü gösterdi ki araç
doğumlarının %96'sı orta bant `random.choice`'dan geliyordu, "icat
gereksinimden doğar" dalı ise 0 kez tetiklenmişti (ölü kod) — keşif,
ihtiyaç reflekslerinden değil, politikanın cömertliğinden doğuyordu.
Yerine tek genel mekanizma: eylem sayımları (.kesif.json). Serbest
bantta en az denenmiş iş seçilir (UCB-benzeri kapalı döngü); "kur araç
doğurur" bilgisi koda YAZILMAZ, sayımın düşüklüğüyle kur kendiliğinden
ilk kararlarda denenir. Keşif artık dünyadan (sayım/nadirlik) doğar,
koddan değil.

İlke: güvenli — yalnızca atolye/ altında, yol kilidi (_safe) ile; host'a
dokunma yok. Diğer organlar gibi: beyin "şu işi yap" der, bu organ
argümanı dünya durumundan KENDİ seçer.

Dünya modeli (Sahne 0-1): pasif tazedede naive tahmin (önceki durum);
eylem kapısında (eylem()) tahmin eylem-koşulludur — her eylemin tipik Δ'si
geçmişten öğrenilir (.beklenen.json), sürpriz = |gerçek Δ − beklenen Δ|.
Sahne 2b'de uygulanamaz iş SEÇİLMEZ (serbest adaylar kapıdan geçer) ve
erken dönüş (no-op) sayıma girmez — sayımlar "gerçekten denenmiş iş"dir.

## Sınıflar (Classes)

### Atolye

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, test_acmaz, test_aliskanlik, test_atolye_onarim

**Açık metodlar:**
- `saglik`
- `durum_vek`
- `tikla`
- `sec_is`
- `eylem`
- `yarat`
- `bak`
- `tasi`
- `sil`
- `kod_duzenle`
- `kur`
- `guc`

**Özel metodlar:**
- `__init__`
- `_durum_yukle`
- `_durum_kaydet`
- `_kesif_yukle`
- `_kesif_kaydet`
- `_beklenen_yukle`
- `_beklenen_kaydet`
- `_guvenli_ad`
- `_safe`
- `_yedek_yolu`
- `_yedekle`
- `_yedekten_yukle`
- `_yedek_sil`
- `_tasi_hedefleri`
- `_serbest_adaylar`
- `_serbest_sec`
- `_kurtarilabilir`
- `_onarilabilir`
- `_icerik_denetle`
- `_bozulmus_mu`
- `_onar`
- `_ast_guvenli_mi`

