# kontrol_katalog.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/kontrol_katalog.py`
- **Açıklama:** kontrol_katalog.py — "gerçekten çalışıyor mu?" sağlık denetimi.

  python3 kontrol_katalog.py            # tek ölçüm (30 sn büyüme farkı)
  python3 kontrol_katalog.py --saat 5   # 5 dakikalık pencere

Bu araç 2026-10-04'teki sessiz durmaya karşı yazıldı: organizma 18 saat
canlı görünüyor, journal doluyordu ama görev eylemi hiç sunulmadığı için
katalog 505 klasörde donmuştu. Tek bakışta görülemiyordu.

DİKKAT: katalog veritabanı SALT OKUNUR açılır. Yazma kipiyle açılan ikinci
bir bağlantı, temiz kapandığında -wal/-shm dosyalarını siler ve çalışan
sürecin verisi görünmez olur (2026-10-05'te yaşandı).

## Fonksiyonlar (Functions)

### yari()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### surec()

**Ne işe yarar:** Çalışan organizma var mı? → (pid, cpu_sn, cwd_dogrulanabilir)

pgrep'e güvenilmez: süreç `python main.py` olarak da
başlatılabiliyor (python3 değil) ve kalıp tutmuyordu — "yok" dedi,
hâlâ çalışıyordu. Bu yüzden /proc taranır: cmdline'da main.py olan
süreçler.

cwd_çakışması yoksa süreç elenir. cwd OKUNAMAZSA (root süreci)
süreç yine döner ama `cwd_dogrulanabilir=None` olur: doğrulanamayan
süreç "yok" sayılmaz.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### _surec_bul()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### db_oku()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### journal_ozet()

**Ne işe yarar:** Son N saniyede: eylem karışımı ve tezgâh sağlığı.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### main()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
