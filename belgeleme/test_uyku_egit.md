# test_uyku_egit.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/test_uyku_egit.py`
- **Açıklama:** test_uyku_egit.py - uyku.py ve egit.py duzeltmelerinin testleri.

  python3 test_uyku_egit.py

Gercek dosyalara/models'e dokunmaz: uyku testleri zeka'yi gecici dizin
saglayan bir taslakla degistirir, subprocess.run'i taklit eder.
Kaynak ASCII-only.

## Sınıflar (Classes)

### TaslakZeka

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

**Açık metodlar:**
- `yol`
- `kayit`

**Özel metodlar:**
- `__init__`


### UykuTest

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

**Açık metodlar:**
- `setUp`
- `tearDown`
- `test_taze_durumda_uyku_yok`
- `test_hatira_bayt_esigi`
- `test_hatira_esik_altinda_tetiklenmez`
- `test_oncelik_en_eski_once`
- `test_hic_egitilmemis_hat_once`
- `test_basarisiz_egitim_yapildi_sayilmaz`
- `test_ustel_geri_cekilme_ve_tavan`
- `test_basari_hata_sayacini_sifirlar`
- `test_hatira_beyin_yoksa_yapildi_sayilmaz`
- `test_hatira_replay_calisir`
- `test_hatira_istisnasi_dongu_cokertmez`
- `test_eski_turkce_anahtar_tasinir`

**Özel metodlar:**
- `_taze`


### KonsolideTest

**Ne işe yarar:** Asama 5 - beyin agirlik budamasi (brain.konsolide) + uyku hatti.

Beyin testleri bellek uzerinde calisir (kaynak dosyaya dokunmaz);
uyku testleri zeka'yi gecici dizin saglayan taslakla degistirir.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

**Açık metodlar:**
- `setUp`
- `tearDown`
- `test_konsolide_zayiflari_budar_icguduleri_korur`
- `test_budama_davranisi_esik_kadar_oynatir`
- `test_uyku_hatti_tanimli_ve_periyodik`
- `test_uyu_surec_ici_cagirir`
- `test_konsolide_beyin_yoksa_yapildi_sayilmaz`
- `test_konsolide_istisnasi_dongu_cokertmez`

**Özel metodlar:**
- `_taze`
- `_beyin`


### EgitTest

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

**Açık metodlar:**
- `setUp`
- `test_bolum_ayrik`
- `test_degerlendirme_tekrarlanabilir_ve_tabanli`
- `test_global_random_durumu_korunur`
- `test_kaydet_false_gercek_damagi_korumaz`

