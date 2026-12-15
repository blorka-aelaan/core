# decision.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/decision.py`
- **Açıklama:** CORE decision — karar verme ve override mantığı.

main.py'deki karar verme bloğunu ayrıştırır:
  * üst-beyin komut seçimi ve action masking
  * komut uygulanabilirlik kontrolü (guvenlik, cooldown, eşik)
  * feasible eylemi düzenleme (komuta göre kısıtlama / genişletme)
  * öz-hedef (oz_hedef) entegrasyonu

## Sınıflar (Classes)

### DecisionEngine

**Ne işe yarar:** Üst-beyin override ve alt-beyin karar motoru.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: organism, test_ag_cevre_entegre, test_hedef_kopru, test_oz_hedef_kalici

**Açık metodlar:**
- `sec_override`
- `duzenle_feasible`
- `komut_baslat`
- `komut_sifirla`
- `komut_ust`
- `idx_ust`
- `guven_ust`
- `kaynak_ust`
- `reddedildi_ust`
- `override_aktif`
- `asm_son`
- `asm_son`
- `ag_tara_sonuc`
- `ag_tara_calisti`
- `budanan_ust`
- `budanan_ust`
- `bag_once_ust`
- `bag_once_ust`
- `azalt_sure`

**Özel metodlar:**
- `__init__`
- `_kopru_bildir`
- `_filtrele_tehlikeli_feasible`

