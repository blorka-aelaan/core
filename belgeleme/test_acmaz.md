# test_acmaz.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/test_acmaz.py`
- **Açıklama:** Açmaz koruması (Sahne 2b canlısı) — refleks aşırı-tekrar kaçışı.

Kontroller:
1) sayim kolunda refleks REFLEKS_ESIK turda bir serbest banda bırakır
   (ritim: 7 bak : 1 kaçış)
2) kaçış kararı sayımın kendisinden gelir (en az denenmiş iş)
3) dünya onarılınca sabır sayacı sıfırlanır
4) eski/yok ölçüm kolları kaçıştan muaf (ölçüm tekrarlanabilirliği)
5) uçtan uca: kilitli dünya (12 bozuk, araç yok) → kaçış → kur →
   araç doğar → guc devreye girer → bozuk sayısı düşer
   (canlı 8.5 saatlik "bak" kilitinin çözüm zinciri)
6) tasi öneki BİR KEZ (grup_grup_x yok); ham hedef kalmayınca no-op
   sayıma girmez (keşif şişmesi/kitlenmesi yok)
7) kota dolu yarat no-op sayılmaz; hayalet (dosyasız) kayıt temizliği
   .durum.json'a yazılır — sahte doluluk yeniden açılışta geri gelmez
8) kur: parça içerikleri TAM korunur ([:400] kesik yok), kuvvet =
   GERÇEK korunan bayt/64 (bedava/ertelenmiş malzeme kuvveti yok)
9) bak onarımı malzemeyi kesmez (eski [:80] yıkımı yok) — guc ile
   aynı tam tur, yazım hatası eylemi çökertmez
10) merak sürprizi = Δ − E[Δ|eylem]: eylemin öğrenilmiş beklenen
   değişiminden sapma; tekrarlanabilir eylem sürpriz üretmez ve
   tahmin modeli .beklenen.json'da kalıcıdır

## Sınıflar (Classes)

### J

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

**Açık metodlar:**
- `log`


## Fonksiyonlar (Functions)

### kilitli()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
