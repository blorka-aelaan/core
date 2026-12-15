# asm_uzuv.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/uzuv/asm_uzuv.py`
- **Açıklama:** CORE Uzuv — x86-64 Assembly Bilgi Tabanı ve Öğrenme Organu

Ayrı beyin dosyası (asm_beyn.json), ayrı günlük dosyası (asm_log.jsonl),
ayrı ders dosyası (asm_dersler.jsonl). Ana organizma beynine karışmaz,
danışmanlık verir.

Kullanım örneği:
    from uzuv.asm_uzuv import AsmUzuv
    asm = AsmUzuv()
    asm.sorgula("RAX")
    asm.dene_kod("mov rax, 5", basarili=True)
    asm.ogren_hata("mov [rax], [rbx]", "bellekten belleğe doğrudan transfer yapılamaz")
    asm.rapor()

## Sınıflar (Classes)

### AsmUzuv

**Ne işe yarar:** x86-64 Assembly bilgi tabanı ve öğrenme organu.

Her örneğe özel kendi beyin ve günlük dosyalarına sahiptir.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: __init__, degerlendirme, test_asm_arama, test_asm_solver, uzuv_entegre

**Açık metodlar:**
- `program_kaydet`
- `program_listele`
- `guncelle_der_veritabani`
- `ogren_hata`
- `dene_kod`
- `test_kod`
- `tahmin_dene`
- `sorgula`
- `numpy_istatistik_analizi`
- `ders_plan_olustur`
- `rapor`
- `assembled_code_exercise`
- `alistirma_degerlendir`
- `log`

**Özel metodlar:**
- `__init__`
- `_yukle_dersler`
- `_yukle_beyn`
- `_kaydet_beyn`
- `_gecerli_mesaj`
- `_komutlar`
- `_deneme_say`
- `_basari_kaydet`
- `_sonuc_isle`
- `_calistir`
- `_ustalik`
- `_generate_hint`
- `_get_solution`

