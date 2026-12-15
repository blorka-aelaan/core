# test_sahne_sezgi.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/test_sahne_sezgi.py`
- **Açıklama:** Sahne anahtarı (z-skor + çok ölçekli Δ), sahne hafızası, sezgi ve ΔS sürprizi.

Yakaladığı hatalar (gerçek journal ölçümünden):
  * ham kosinüs her çifti ~1.0 gösteriyordu (ortak pozitif taban)
  * komut başına tek centroid: en fazla 12 prototip, olumlu/olumsuz durum birbirine eriyordu
  * sezgi ödülü sonradan süslüyor ve hafızaya geri yazılıyordu (geri besleme döngüsü)
  * tek kare ΔS ~5e-5: ağa görünmezdi
  * E_{t-1} uygulanan eylem değil softmax dağılımıydı; tahmin hatası yoktu
  * kavram hafızası diske yazılmıyordu

## Fonksiyonlar (Functions)

### taze_kok()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### beyin()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### sinyal()

**Ne işe yarar:** Pozitif ortak tabanlı sinyal: sadece birkaç boyut oynar (gerçek journal'a benzer).

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_welford_isinma_sifir_sonra_ortalama_etrafinda()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_welford_kosinus_ortak_tabani_yok_eder()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_welford_donustur_mutasyonsuz_ve_nan_guvenli()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_welford_unutmali_pencere_kaymayi_izler()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_delta_ema_yavas_surusu_tek_kareden_cok_daha_gorunur()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_delta_ilk_ornek_sifir_ve_kirpilir()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### sahne()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_kavram_ayni_isaretli_birlestirir_zit_isaretli_ayirir()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_kavram_notr_odul_notrle_birlesir_dolmayi_onler()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_kavram_kapasite_dusuk_odul_sayi_atilir_en_eskisi_degil()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_kavram_isinma_sifir_sahneyi_yazmaz()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_kavram_256_prototip_gercekten_dolabilir()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_sezgi_tum_komutlardan_beklenen_odulu_cikarir()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_sezgi_az_kanitta_buzulur()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_sec_sezgi_karari_etkiler_ve_hafizaya_susleme_yazmaz()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_organism_kaynagi_odulu_susleme_yapmiyor()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### _ogret()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_surpriz_ogrenilmis_hamlede_dusuk_beklenmedikte_yuksek()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_eylem_bildirilmezse_surpriz_sifir_ve_onehot_uygulanan()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_surpriz_boyutu_hataya_katilmaz_kendine_gonderme_yok()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_organism_surpriz_beslemesi_ve_uygulanan_eylem_baglantisi()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_v2_kapaliyken_eski_slotlar_v2_aciksa_ema_ve_onehot()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_ham_s_t_sozlesmesi_korunur_mlp_ham_girer()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_kalicilik_sahne_hafizasi_yeniden_baslatmada_korunur()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_kalicilik_bozuk_sahne_verisi_taze_baslar()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_yan_sinif_init_atlasa_da_calisir()

**Ne işe yarar:** test_ust_beyn'deki gibi __init__'i atlayan sınıflar yeni alanlar olmadan da çalışmalı.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
