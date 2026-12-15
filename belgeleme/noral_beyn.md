# noral_beyn.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/noral_beyn.py`
- **Açıklama:** CORE Nöral Beyn v2 — pure Python (tensor yok, sadece math/random).

Çok katmanlı perceptron (MLP), geri yayılımla öğrenir.
Ağırlıklar zeka/nn_*.json dosyalarında kalıcı olarak saklanır.
Uyku sırasında konsolidasyon yapılır (uykuda `kaydet()` çağır).

v2 farkları:
  * momentum gerçekten kullanılıyor (sönümlü biçim: etkin adım ≈ lr kalır)
  * ileri/geri geçiş list-comprehension + map(mul) + transpoze önbelleği ile hızlı
  * her örnekte değil, `kaydet_aralığı` adımda bir diske atomik olarak yazar
  * bozuk dosya sessizce ezilmez: `.bozuk` olarak yedeklenir
  * gerçek MSE ve gerçek öğrenme sayacı (adım)
  * isteğe bağlı: tanh gizli/çıkış katmanı, çapraz-entropi kaybı, L2
Varsayılanlar eski dosyalarla uyumludur (sigmoid + mse).

## Sınıflar (Classes)

### NöralBeyn

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: _tavan_test, ab_asm_nn, decision, degerlendirme, main, olcum_ablasyon, olcum_sahne, olcum_sezgi, organism, test_ag_cevre_entegre, test_hedef_kopru, test_learning_quality, test_oz_hedef_kalici, test_sahne_sezgi, test_surec, test_ust_beyn, test_ust_kalicilik, test_zamansal_kanal, training

**Açık metodlar:**
- `çekirdekler`
- `ileri_geçiş`
- `geri_yayılış`
- `backward`
- `öğren`
- `kaydet`
- `W1`
- `b1`
- `W2`
- `b2`
- `n_out`
- `n_in`
- `saglik`
- `rapor`
- `tahmin`
- `predict`

**Özel metodlar:**
- `__init__`
- `_doğrula`
- `_yükle`
- `_başlat`
- `_hız_sıfırla`
- `_transpoze_güncelle`
- `_sigmoid`
- `_sigmoid_türev`
- `_softmax`
- `_ileri_geçiş_iç`
- `_geri_yayılış_iç`


### WelfordNormalizer

**Ne işe yarar:** Koşan Welford ortalaması/σ'sı ile boyut başına z-skor (saf Python).

* `isinma` örnekten önce 0 vektörü döner (σ henüz anlamsız).
* σ, `std_taban` ile tabanlanır. Gerçek journal'da (202 ust_ogren, boşta dönem) canlı
  boyutların σ'sı 1e-4..9e-3: 0.05 gibi bir taban gerçek varyasyonu boğuyor (sahne
  benzerliği >0.6 oranı %14 -> %30). 1e-3 (sensör çözünürlüğü mertebesi) ölü boyuttaki
  1e-5'lik titremenin ±3'e şişmesini engeller, gerçek sapmayı korur. Ölçüm: ızgara
  taban∈{1e-4,1e-3,3e-3,1e-2}; 1e-3 en ayrıştırıcı ve gürültüde en az şişen seçimdi.
* `pencere` sonrası unutmalı (üstel) Welford: dağılım kayarsa istatistik izler.
* ±`kirp` σ kırpması (aykırı değer koruması).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: _tavan_test, ab_asm_nn, decision, degerlendirme, main, olcum_ablasyon, olcum_sahne, olcum_sezgi, organism, test_ag_cevre_entegre, test_hedef_kopru, test_learning_quality, test_oz_hedef_kalici, test_sahne_sezgi, test_surec, test_ust_beyn, test_ust_kalicilik, test_zamansal_kanal, training

**Açık metodlar:**
- `donustur`
- `guncelle_ve_donustur`
- `to_dict`
- `from_dict`

**Özel metodlar:**
- `__init__`
- `_n_etkin`


### CokOlcekliDelta

**Ne işe yarar:** Δ = EMA_hızlı(z) − EMA_yavaş(z). Tek kare farkı yerine 'ivme ve yön'.

z zaten σ biriminde olduğundan çıktı da σ cinsindendir; ±`kirp`'e kırpılır.
İlk örnekte iki EMA da o örnekle başlatılır (sıfırdan başlatma sahte ivme üretirdi).
hızlı≈son 3 tik, yavaş≈son 20 tik.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: _tavan_test, ab_asm_nn, decision, degerlendirme, main, olcum_ablasyon, olcum_sahne, olcum_sezgi, organism, test_ag_cevre_entegre, test_hedef_kopru, test_learning_quality, test_oz_hedef_kalici, test_sahne_sezgi, test_surec, test_ust_beyn, test_ust_kalicilik, test_zamansal_kanal, training

**Açık metodlar:**
- `guncelle`
- `to_dict`
- `from_dict`

**Özel metodlar:**
- `__init__`


### SahneTakipcisi

**Ne işe yarar:** Ham S_t -> (z, Δ, sahne). Tik başına BİR kez `guncelle`; geri kalan her şey `sahne_bak`.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: _tavan_test, ab_asm_nn, decision, degerlendirme, main, olcum_ablasyon, olcum_sahne, olcum_sezgi, organism, test_ag_cevre_entegre, test_hedef_kopru, test_learning_quality, test_oz_hedef_kalici, test_sahne_sezgi, test_surec, test_ust_beyn, test_ust_kalicilik, test_zamansal_kanal, training

**Açık metodlar:**
- `guncelle`
- `sahne_bak`
- `to_dict`
- `from_dict`

**Özel metodlar:**
- `__init__`


### DunyaDeltaModeli

**Ne işe yarar:** (bağlam, UYGULANAN komut) -> beklenen sonraki-tik Δz. Tablolu, üstel ortalama.

Mevcut `dunya_modeli` beklenen ÖDÜLÜ tutar; bu model beklenen DEĞİŞİMİ tutar. Hamle
sonrası gerçek Δz ile beklenen Δz arasındaki fark "hamlem işe yaramadı / dünya beklediğim
gibi tepki vermedi" sinyalidir. Kendine gönderme döngüsünü kırmak için sürpriz boyutu
(IDX_SURPRIZ) hataya katılmaz.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: _tavan_test, ab_asm_nn, decision, degerlendirme, main, olcum_ablasyon, olcum_sahne, olcum_sezgi, organism, test_ag_cevre_entegre, test_hedef_kopru, test_learning_quality, test_oz_hedef_kalici, test_sahne_sezgi, test_surec, test_ust_beyn, test_ust_kalicilik, test_zamansal_kanal, training

**Açık metodlar:**
- `tahmin`
- `guncelle_ve_hata`
- `hata_surprize`
- `to_dict`
- `from_dict`

**Özel metodlar:**
- `__init__`
- `_anahtarlar`


### NöralUstBeyn

**Ne işe yarar:** NöralBeyn MLP'yi sarmalayan pure-Python üst beyin.

Tüm karar mantığı (action masking, güven eşiği, doğrulama puanı,
override ömrü, ASM entegrasyonu, kalıcılık) burada pure Python ile
uygulanmıştır. ust_beyn.py'deki NumPy bağımlılığı buradan kaldırıldı.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: _tavan_test, ab_asm_nn, decision, degerlendirme, main, olcum_ablasyon, olcum_sahne, olcum_sezgi, organism, test_ag_cevre_entegre, test_hedef_kopru, test_learning_quality, test_oz_hedef_kalici, test_sahne_sezgi, test_surec, test_ust_beyn, test_ust_kalicilik, test_zamansal_kanal, training

**Açık metodlar:**
- `beyin_sinyali_al`
- `baglam_anahtari`
- `komut_baglam_anahtari`
- `komut_uygun_mu`
- `zamansal_guncelle`
- `eylem_uygulandi`
- `kavram_hafizasi_sorgula`
- `kavram_kaydet`
- `kavram_sezgi`
- `uygun_maske`
- `komut_adi`
- `komut_kanit_puani`
- `komut_her_kosulda_gecerli_mi`
- `eylem_katalogunu_yukle`
- `eylem_uygulanabilir_mi`
- `eylem_degeri`
- `en_iyi_eylem_sec`
- `eylem_ogren`
- `W1`
- `b1`
- `W2`
- `b2`
- `n_out`
- `n_in`
- `sec`
- `komut_uygulanabilir_mi`
- `ogren`
- `reddedildi_ogren`
- `komut_ayarla`
- `azalt_sure`
- `aktif_komut`
- `uzuv_sonucu_al`
- `asm_sistemi`
- `asm_öğren`
- `asm_rapor`
- `asm_kod_dene`
- `asm_istatistik`
- `asm_ornek_coz`
- `scan_hazir_mi`
- `scan_calistir`
- `scan_sinyali_kaydet`
- `scan_odulu_besle`
- `scan_ozeti`
- `save`

`uzuv_sonucu_al`, her uzuvdan gelen en yeni istek sonucunu çalışma belleğinde
tutar; daha eski istek kimliğine sahip yanıtları kabul etmez.
`beyin_sinyali_al`, AraBeyin'den gelen en yeni sağlık sinyalini alır ve
`beyin_sinyalleri` alanıyla kalıcı duruma yazar.
ASM oturum sonucu ve `asm_istatistik()` içindeki `durum`, ASM uzvunun son
öğrenme penceresini sınıflandırılmamış görev ölçümleriyle bildirir.

**Özel metodlar:**
- `__init__`
- `_takip`
- `_dunya_delta_al`
- `_sahne_guncelle`
- `_sahne_icin`
- `_mlp_girisini_uydur`
- `_mlp_girisi`
- `_odul_sinifi`
- `_guven_hesapla`
- `_kaydet_hata`
- `_dogrulama_puani`
- `_hedef_oncelik_puani`
- `_dunya_model_tahmini`
- `_dunya_model_guncelle`
- `_uzun_hafizayi_guncelle`
- `_ozben_durumu`
- `_eylem_komut_hint`
- `_agirlik_sekli_gecerli`
- `_agirliklari_yukle`
- `_agirlik_karantina`
- `_load`


## Fonksiyonlar (Functions)

### _clamp01()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: _tavan_test, ab_asm_nn, decision, degerlendirme, main, olcum_ablasyon, olcum_sahne, olcum_sezgi, organism, test_ag_cevre_entegre, test_hedef_kopru, test_learning_quality, test_oz_hedef_kalici, test_sahne_sezgi, test_surec, test_ust_beyn, test_ust_kalicilik, test_zamansal_kanal, training

### vektor_normalize()

**Ne işe yarar:** Vektörü L2 ile normalize eder. Sıfır vektörü geri döndürür.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: _tavan_test, ab_asm_nn, decision, degerlendirme, main, olcum_ablasyon, olcum_sahne, olcum_sezgi, organism, test_ag_cevre_entegre, test_hedef_kopru, test_learning_quality, test_oz_hedef_kalici, test_sahne_sezgi, test_surec, test_ust_beyn, test_ust_kalicilik, test_zamansal_kanal, training

### kosinus_benzerligi()

**Ne işe yarar:** İki vektör arasındaki kosinüs benzerliği (-1 .. 1).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: _tavan_test, ab_asm_nn, decision, degerlendirme, main, olcum_ablasyon, olcum_sahne, olcum_sezgi, organism, test_ag_cevre_entegre, test_hedef_kopru, test_learning_quality, test_oz_hedef_kalici, test_sahne_sezgi, test_surec, test_ust_beyn, test_ust_kalicilik, test_zamansal_kanal, training

### kavram_bagla()

**Ne işe yarar:** İki bağımsız kavramı eleman bazlı çarpar (Binding).

Örnek: V_CPU_YUKSEK ⊗ V_AG_AKTIF = "Dışarıdan Ağ Saldırısı" kavramı.
Çıktı aynı boyutta kalır veNormalize edilir.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: _tavan_test, ab_asm_nn, decision, degerlendirme, main, olcum_ablasyon, olcum_sahne, olcum_sezgi, organism, test_ag_cevre_entegre, test_hedef_kopru, test_learning_quality, test_oz_hedef_kalici, test_sahne_sezgi, test_surec, test_ust_beyn, test_ust_kalicilik, test_zamansal_kanal, training

### kavram_birlestir()

**Ne işe yarar:** İki kavramı eleman bazlı toplar (Bundling / Süperpozisyon).

Aynı anda gerçekleşen olayları tek bir sahnede toplar.
Çıktı aynı boyutta kalır ve Normalize edilir.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: _tavan_test, ab_asm_nn, decision, degerlendirme, main, olcum_ablasyon, olcum_sahne, olcum_sezgi, organism, test_ag_cevre_entegre, test_hedef_kopru, test_learning_quality, test_oz_hedef_kalici, test_sahne_sezgi, test_surec, test_ust_beyn, test_ust_kalicilik, test_zamansal_kanal, training

### zamansal_delta()

**Ne işe yarar:** ΔS = S_t - S_{t-1} (HAM vektörler). Normalize EDİLMEZ: büyüklük bilgisi korunur.

İlk tikte (önceki yok) ya da boyut uyuşmazsa sıfır vektör döner. [-1, 1]'e kırpılır.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: _tavan_test, ab_asm_nn, decision, degerlendirme, main, olcum_ablasyon, olcum_sahne, olcum_sezgi, organism, test_ag_cevre_entegre, test_hedef_kopru, test_learning_quality, test_oz_hedef_kalici, test_sahne_sezgi, test_surec, test_ust_beyn, test_ust_kalicilik, test_zamansal_kanal, training

### paralel_vektor()

**Ne işe yarar:** Benzerlik/anahtar amaçlı birim vektör: bundle(norm(S_t), norm(ΔS)).

Yalnızca kosinüs karşılaştırması içindir (kavram hafızası vb.); MLP girişi DEĞİLDİR,
çünkü normalizasyon mutlak seviye bilgisini yok eder.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: _tavan_test, ab_asm_nn, decision, degerlendirme, main, olcum_ablasyon, olcum_sahne, olcum_sezgi, organism, test_ag_cevre_entegre, test_hedef_kopru, test_learning_quality, test_oz_hedef_kalici, test_sahne_sezgi, test_surec, test_ust_beyn, test_ust_kalicilik, test_zamansal_kanal, training

### _kirp()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: _tavan_test, ab_asm_nn, decision, degerlendirme, main, olcum_ablasyon, olcum_sahne, olcum_sezgi, organism, test_ag_cevre_entegre, test_hedef_kopru, test_learning_quality, test_oz_hedef_kalici, test_sahne_sezgi, test_surec, test_ust_beyn, test_ust_kalicilik, test_zamansal_kanal, training

### _softmax_python()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: _tavan_test, ab_asm_nn, decision, degerlendirme, main, olcum_ablasyon, olcum_sahne, olcum_sezgi, organism, test_ag_cevre_entegre, test_hedef_kopru, test_learning_quality, test_oz_hedef_kalici, test_sahne_sezgi, test_surec, test_ust_beyn, test_ust_kalicilik, test_zamansal_kanal, training

### topla_sinyalleri()

**Ne işe yarar:** Tüm alt sistemlerden tek bir SINYAL_BOYUT'luk vektör üretir (pure Python).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: _tavan_test, ab_asm_nn, decision, degerlendirme, main, olcum_ablasyon, olcum_sahne, olcum_sezgi, organism, test_ag_cevre_entegre, test_hedef_kopru, test_learning_quality, test_oz_hedef_kalici, test_sahne_sezgi, test_surec, test_ust_beyn, test_ust_kalicilik, test_zamansal_kanal, training
