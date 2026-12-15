# degerlendirme.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/degerlendirme.py`
- **Açıklama:** CORE ASM Öğrenme Değerlendirmesi (v2)

asm_ogren.py'ye dokunmaz; core/ klasöründe yanında çalışır.

AYNI sabit sınavı üç koşulda çözer:
  duz     : ağırlık hep 1, state yok            -> saf arama (taban)
  agirlik : öğrenilmiş op-aile ağırlıkları      -> compare() ile aynı şey
  tam     : ağırlık + başarısız önbellek + primitikler + kayıtlı programlar
"düz -> ağırlık" farkı ağırlık öğrenmesini, "ağırlık -> tam" farkı state'in
(önbellek/primitik/program) katkısını gösterir.

Sınav ilk çalıştırmada üretilip sinav_kumesi.json'a yazılır ve bir daha
DEĞİŞMEZ (--yenile hariç); böylece günler arası sonuçlar karşılaştırılabilir.
Her çalıştırma degerlendirme_gecmis.jsonl'e bir satır ekler.

Kullanım:
    python3 degerlendirme.py
    python3 degerlendirme.py --madde 30 --butce 20000 --seviyeler 1,2

## Fonksiyonlar (Functions)

### asm_olustur()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### state_yukle()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### sinav_uret()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### sinav_yukle_veya_uret()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### gorev_olustur()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### kosul_coz()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### wilson()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### ozetle()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### hucre()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### main()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
