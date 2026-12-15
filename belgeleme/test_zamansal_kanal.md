# test_zamansal_kanal.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/test_zamansal_kanal.py`
- **Açıklama:** Zamansal kanallar: ham S_t / ΔS / E_{t-1} ayrımı.

Yakaladığı hatalar:
  * organism paralel (normalize) vektörü S_{t-1} diye saklıyordu -> ΔS sahte çıkıyordu
  * paralel vektör MLP'ye giriyor, mutlak seviye bilgisi yok oluyordu
  * E_{t-1} hiç güncellenmiyordu
  * kanal açılıp kapanınca eğitilmiş ağırlıklar karantinaya düşüyordu

## Fonksiyonlar (Functions)

### taze_kok()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### yakin()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### norm()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### beyin()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_delta_sabit_durumda_sifir()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_delta_olcegi_korur_ve_isaretlidir()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_delta_ilk_tik_ve_boyut_uyusmazligi()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_delta_kirpilir()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_paralel_birim_ve_sifir_korumali()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_topla_sinyalleri_artik_hep_ham_doner()

**Ne işe yarar:** Eski paralel dönüş kaldırıldı: onceki_* verilse de çıktı ham S_t olmalı.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_zamansal_guncelle_ham_saklar_ve_sabitte_delta_sifir()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_zamansal_guncelle_gercek_degisimi_gorur()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_niyet_sec_sonrasi_guncellenir_ve_tik_icinde_donuk()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_kanal_kapaliyken_eski_sozlesme()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_kanal_acikken_yerlesim_ayri_slotlar()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_kanal_acikken_delta_cikisi_etkiler()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_ogren_zamansal_false_sifir_kanal_kullanir()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### egit()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_kanal_acilinca_egitilmis_ag_korunur()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_kanal_kapaninca_ag_karantinaya_dusmez()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_giris_boyutu_kayda_yazilir()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_organism_baglantisi_ham_doner_ve_delta_dogru()

**Ne işe yarar:** _topla_sinyal_ust ham S_t dönmeli; ΔS gerçek ham değişimden gelmeli.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
