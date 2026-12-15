# test_capraz_kanit.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/test_capraz_kanit.py`
- **Açıklama:** Çapraz (×) özelliklerin KANIT toplamaması — regresyon testi.

KÖK NEDEN 4 (2026-10-22): bağlam çaprazları kombinatoryal olarak üretilir
(N bağlam jetonu → N(N-1)/2 çift). `record_usage()` her çapraza otomatik
kanıt yazdığı için kanıt tablosu gürültüyle doluyordu. Ölçülen canlı beyin:
6.923 kullanım girdisinin 5.732'si (%82,8) çaprazdı; çapraz bağlantılar
8.427 linkin 6.374'ü (%75,7) idi.

Kanıt, budamanın TEK yaşam kaynağı olduğu için bu gürültü, ölü çapraz
bağlantıları "kanıtlı" görünerek koruyordu.

Kontroller:
1) record_usage() çapraz özelliklere kanıt YAZMAZ
2) normal (tekil) özellikler kanıt almaya DEVAM EDER
3) Çapraz bağlantı AĞIRLIKLARI korunur (skor nötr)
4) Eski brain.json'daki birikmiş çapraz kanıt load()da temizlenir
5) load() sonrası çapraz ağırlık korunur → skor değişmez
6) Temizlik sonrası zayıf çapraz bağlantılar budanabilir
7) save→load→load sabit nokta korunur (çapraz kanıt geri gelmez)

Çalıştırma: python3 test_capraz_kanit.py

## Fonksiyonlar (Functions)

### kontrol()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### gecici_yol()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
