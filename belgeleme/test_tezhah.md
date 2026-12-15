# test_tezhah.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/test_tezhah.py`
- **Açıklama:** test_tezhah.py — tezgâh/görev organının REGRESYON testleri.

Çalıştır:  python3 test_tezhah.py

Bu dosya bir hatayı kalıcı olarak kapatır: 2026-10-04 23:33'te
gorev.json'daki `hedef` 600→20 düşürüldü; 505 klasör kataloglanmış bir
organizmada `bitti_mi()` bir daha False olmadı ve görev 18 saat boyunca
görünmez biçimde durdu (beyin boşta kalan bir yürüyüşte döngüye girdi).
Testler o tuzağı ve derinleşme davranışını kilitler.

## Fonksiyonlar (Functions)

### ok()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### gecici()

**Ne işe yarar:** Güvenli geçici klasör → /tmp içinde mutlak yol.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### temizle_kalanlar()

**Ne işe yarar:** Daha önce sızan tez_* klasörlerini sök → silinen sayı.

(Kök neden düzeltildi: `world_dir = tmp.name` yalnızca BAŞIN verip
klasörü proje dizininde yaratıyordu; test ise sadece /tmp'dekini
siliyordu → her test koşusu bir tez_test_* + 48 KB boş DB bırakıyordu.)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### govde()

**Ne işe yarar:** Gerçek Body (güvenli komut listesi) + Tezgah; geçici world.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### agac()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_hedef_tezgahi_kapatmaz()

**Ne işe yarar:** CANLI TUZAK: hedef küçük, katalog büyük → görev sunulmaya devam etmeli.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_derinlesme()

**Ne işe yarar:** Kuyruk boşaldığında görev kapanmamalı, derinleşmeli.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_butce()

**Ne işe yarar:** Bütçe dolunca gerçekten kapanmalı.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_ayni_klasor_iki_kez_yazilmaz()

**Ne işe yarar:** Tazeleme aynı satırı çoğaltmamalı, sayacı artırmalı.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_salt_okunur_wal_korur()

**Ne işe yarar:** Salt okunur açılış, çalışan sürecin WAL'ını silmemeli.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_katalog_eszamanli_yazma()

**Ne işe yarar:** Geçici yazıcı kilidi bağlantıyı bozmadan aşılmalı.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_kok_tespiti_ve_kilit()

**Ne işe yarar:** `proje_kok()` bir dizin fazla kaymamalı (sıfırlama kilidi buna bağlı).

05.10'da kök `Genel/` olarak hesaplanmış, `organizma_yasiyor` hiçbir
süreç bulamamış ve sıfırlama çalışan organizmanın veritabanını
arşivlemişti (süreç hâlâ arşivlenmiş inode'a yazıyordu).

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_stderr_veri_sayilmaz()

**Ne işe yarar:** find stderr'ı YOL sayılmamalı — 05.10'da 27 sahte kayıt böyle girdi.

`find: '/root': Permission denied` satırları stdout'a karışıp kuyruğa
giriyor, sonra "klasör" diye kataloglanıyordu: /root, /etc/redis gibi
dizinler okunmadan "tarandı" sayılıyordu.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_prune_dislanan_agac_inmez()

**Ne işe yarar:** Dışlanan ağaç NE çıktığa girer NE de "erişilemez" sayısına.

Eski kod `-not -path` kullanıyordu: bu yalnızca ÇIKTIYI filtreler, find
/proc, /sys içine inmeye devam eder → binlerce "Permission denied"
stderr gürültüsü ve boşa CPU. Doğrusu `-prune` (ağacı hiç inmemek).

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### test_goc_sonu_carpitar_m()

**Ne işe yarar:** Göç, var olan satırların `son`/`sayac` değerini DEĞİŞTİRMEMELİ.

`ice_aktar` her doğuşta JSONL'i yeniden okur. Eski davranış tüm
katalogun `son` değerini "göç zamanı" yapıyordu → alan artık "diskte
en son ne zaman görüldü" demek olmuyordu, `sayac` da şişiyordu.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### main()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
