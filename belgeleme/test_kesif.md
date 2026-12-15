# test_kesif.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/test_kesif.py`
- **Açıklama:** Aşama 6b — keşif kör noktası regresyon testi (canlı dersi).

Canlı ders (2026-10-19, 5.5 saat sıfır görev): keşif havuzu score>=0
filtresiyle {rest}'e inince cmd:* keşfe bile giremiyordu — yeniden
denenmeyen eylemin skoru asla düzelmez, kalıcı kör nokta.

Kontroller:
1) EPS_TABAN: marj devasa olsa bile keşif eps'i tabanın altına inmez
2) KESIF_TAM: score>=0 havuzu tek eyleme insen bile, keşfin bir kısmı
   TAM havuzdan (negatif skorlu adaylar dahil) seçim yapar
3) Uyanma: negatife çökmüş ama aslında kazandıran bir kapı, keşif
   tekrarlayınca skoru hızla pozitife döner (delta kuralı)

## Fonksiyonlar (Functions)

### test_eps_taban()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_tam_havuz()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_uyanma()

**Ne işe yarar:** Negatife çökmüş kazançlı kapı keşifle yeniden bulunca skoru döner.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
