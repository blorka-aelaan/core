# katalog.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/katalog.py`
- **Açıklama:** katalog.py — katalog deposu: SQLite (yalnızca stdlib).

Neden PostgreSQL değil:
  * Bu proje "sıfır bağımlılık, saf stdlib" ilkesiyle yaşar. Organizmanın
    görevi dışarıdaki bir servisin (veritabanı sunucusu) ayakta olmasına
    bağımlı OLAMAZ — servis düşerse iş durur. Kimlik, bağlantı havuzu,
    WAL/vacuum, collation yok. SQLite tek dosya: `cp core/` başka
    makinede de çalışır, günlük gözle okunur, organizma ölse de katalog
    diskte kalır. PostgreSQL'e geçiş ileride mümkün (aynı şema).

Ne kazandırır:
  * **Tekrar imkânsız**: `yol` PRIMARY KEY → aynı klasör/dosya ikinci kez
    yazılamaz. Bugün koruma sadece süreç içi `yapilan` setine dayanıyordu;
    veritabanı seviyesinde kural değişmez.
  * **Sorgu**: "tüm .conf dosyaları", "1 MB'tan büyükler", "hangi aile"
    → tüm dosyayı Python'da taramak yerine indeksli sorgu.
  * **Tazeleme**: kayıt üstüne yazılır, `sayac` artar → "bu klasör sayıldı"
    bilgisi asla kaybolmaz, ama veri tazelenebilir.

## Sınıflar (Classes)

### Katalog

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_dizin, egit_risk, gorev, test_tezhah

**Açık metodlar:**
- `kapat`
- `klasor_yaz`
- `erisilemezler`
- `supheli_temizle`
- `dosya_yaz`
- `yapilanlar`
- `klasor_sayisi`
- `dosya_sayisi`
- `rastgele_calistirilabilir`
- `adlar`
- `dosya_satirlari`
- `yurutulebilirler`
- `yurutulebilir_sayisi`
- `rastgele_klasor`
- `istatistik`
- `ice_aktar`
- `jsonl_aktar`

**Özel metodlar:**
- `__init__`
- `_kaliteli_yaz`
- `_yurutulebilir`


## Fonksiyonlar (Functions)

### norm()

**Ne işe yarar:** Yol normalizasyonu: aynı klasör/dosya TEK sayılsın.

`/etc`, `/etc/`, `/etc/.`, `//etc`, `/etc/./x` ve `/usr/lib/../lib/x`
→ hepsi kanonik tek biçime iner.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_dizin, egit_risk, gorev, test_tezhah

### uzanti()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_dizin, egit_risk, gorev, test_tezhah

### proje_kok()

**Ne işe yarar:** Proje kökü (bu dosyanın bulunduğu dizin).

DİKKAT: burada TAM BİR dirname yeterlidir. Bir kez daha çağrılırsa kök
bir üst dizine (Genel/) kayar, `organizma_yasiyor` hiçbir süreç
bulamaz ve sıfırlama kilidi sessizce düşer. 05.10'da böyle oldu:
çalışan organizmanın veritabanı arşivlenip yerine boş bırakıldı,
süreç arşivlenmiş inode'a yazmaya devam etti.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_dizin, egit_risk, gorev, test_tezhah

### anlik_kopya()

**Ne işe yarar:** Canlı veritabanından TUTARLI anlık kopya al → kopya yolu.

Neden şart: canlı WAL veritabanını başka bir süreç doğrudan okuduğunda,
yazıcı checkpoint yapıp -wal'ı değiştirdiği anda okuyucu
"database disk image is malformed" hatası alabilir (05.10 19:20'de
yaşandı — sağlık aracı okurken organizmanın _jsonl_aktar'ı bu hatayı
gördü). Kopya, SQLite'ın kendi online-backup protokolüyle alınır:
kilitli sayfa kopyalama, tutarlı anlık görüntü, okuyucu-kırıcı değil.

Doğrudan dosya kopyası (shutil.copy) YETERLİ DEĞİLDİR: -wal içindeki
commit'ler kopyalanmaz veya kırılır.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_dizin, egit_risk, gorev, test_tezhah

### organizma_yasiyor()

**Ne işe yarar:** Bu projede çalışan `main.py` süreci var mı? (PID veya None)

Yazma yapan bir sürecin veritabanını silmek/taşımak, o sürecin
tanıtıcılarını sahipsiz bırakır (05.10'da yaşanan WAL kazası).
Bu yüzden sıfırlama çalışan bir organizmaya sessizce uygulanmaz.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_dizin, egit_risk, gorev, test_tezhah

### sifirla()

**Ne işe yarar:** Katalog deposunu arşivleyip BOŞ olarak yeniden kur.

Silmez, arşivler: `world/katalog/arsiv/<damga>/` altına katalog.db
(+ -wal/-shm) ve JSONL dışa aktarımları taşınır. Böylece "sıfırla"
geri alınabilir bir işlemdir.

Döner: {"arsiv": yol, "tasinan": [...], "pid": pid, "uyari": str}

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_dizin, egit_risk, gorev, test_tezhah
