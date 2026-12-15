# ag.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/ag.py`
- **Açıklama:** ag — ağ sinir ucu: gözlemci (FAZ 1)

Bu modül SADECE veri toplar:
  - hiçbir karar vermez, hiçbir şeyi durdurmaz
  - 3 dakikada bir tüm çalışan süreçleri özellik vektörüyle yazar
    → uzuv_veri.jsonl  (her satır = bir eğitim örneği, sid ile gruplanır)
  - dpkg'ye ait olmayan / gölge dizindeki süreçlere GEÇİCİ etiket
    "bilinmeyen" — asıl sınıfı insan |sinif= ile veya Faz 2'de
    eğitilmiş uzuv beyni verecek
  - Faz 2 modeli (zeka/uzuv.json) varsa bilinmeyenleri sınıflar →
    zeka/uzuv_durum.json + jurnal uzuv_sinif. SADECE gözlem:
    hiçbir kararı yok, aktüatör/göz OYU Faz 3'te organ oylamasıyla gelir
Sudo ile çalıştır: root süreçlerin /proc/PID/exe'si okunur.
    sudo python3 ag.py          # sürekli döngü (3 dk'da bir)
    sudo python3 ag.py --tek    # tek çekim (test)

## Fonksiyonlar (Functions)

### _okunabilir_yap()

**Ne işe yarar:** Hem root'lu (sudo) hem emrah'lı süreçler yazabilsin — 666.

Gerekçe: sudo'suz başlatma veri kaybına yol açıyordu (root dosya
emrah tarafından append edilemiyordu). Dosya zaten salt-okunur
eğitim verisi; erişim paylaşımı kasıtlı.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### boyut_kontrol()

**Ne işe yarar:** Veri 20 MB dolar ise arşive taşı (journal disiplini).

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### paket_bul()

**Ne işe yarar:** /usr/bin/foo → hangi paket? (dosya sistemi öğretmen) — önbellekli.

dpkg veritabanı bazen usr-merge öncesi yolu tutar:
  diskte /usr/lib/systemd/systemd ama kayıtlı /lib/systemd/systemd.
Bu yüzden varyantlar da denenir (kullan.py ile aynı öğretmenlik).

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### dizin_sinif()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### ilk_etiket()

**Ne işe yarar:** Nesnel öğretmenin geçici hükmü — insan/Faz2 düzeltir.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### _uzuv_modeli()

**Ne işe yarar:** Faz 2 modeli — dosya oynadığında yeniden yükle (mtime).

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### sinifla()

**Ne işe yarar:** Bilinmeyenleri Faz 2 modeliyle sınıfla → (sayim|None, riskli).

Model yoksa (None, []) — FAZ 1 veri toplamaya devam eder, hiçbir
şey kırılmaz. Zayıf oto-etiket (govde/guvenli) bozulmaz; yalnızca
"bilinmeyen"ler modele sorulur — model de bilmezse o sınıfta kalır.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### _ps_tablo()

**Ne işe yarar:** Tüm süreçler (sudo ile tüm kullanıcılar).

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### _ss_tablo()

**Ne işe yarar:** ss -tunap → pid → [soket]. Sudo ile root süreçlerin de pid'i görünür.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### cekim()

**Ne işe yarar:** Tek çekim: tüm süreçler + ağ durumu → satırlar + jurnal özeti.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### main()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
