# sistem_hafiza.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/sistem_hafiza.py`
- **Açıklama:** sistem_hafiza — sistemin sabit/yarı-sabit özelliklerini öğren ve sakla.

Organizma her başlatmada bunları sıfırdan keşfetmek zorunda kalmaz.
Dosya: zeka/sistem_hafiza.json  (atomik, her güncellemede yeniden yazılır)

Öğrenilenler:
  cpu      — çekirdek sayısı, mimari, model adı
  ram      — toplam RAM (KB), yaklaşık sınıf
  kernel   — kernel sürümü
  dagitim  — işletim sistemi adı + sürümü
  hostname — makine adı
  disk     — bağlı dosya sistemleri (/, /home vb.)
  ag       — ağ arayüzleri ve MAC adresleri (gizli tutulur: hash)
  guc      — batarya var mı? (laptop/masaüstü/sunucu tahmini)

Organizma main.py'de başlarken sistem_hafiza.yukle() ile okur;
bağlam jetonları brain.stimulus()'a geçirilir.
Her 24 saatte bir (uyku döngüsünde) sistem_hafiza.tazele() çağrılır:
sabit değerler (cpu, mimari) korunur, değişkenler (disk doluluk) güncellenir.

Kullanım:
    import sistem_hafiza
    sh = sistem_hafiza.yukle()          # varsa oku, yoksa öğren
    jetonu = sistem_hafiza.jeton(sh)    # beyin uyaran tokenı

## Fonksiyonlar (Functions)

### _calistir()

**Ne işe yarar:** Komutu çalıştır, (ok, çıktı) döndür. Hata → ("", False).

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### _cpu_ogren()

**Ne işe yarar:** CPU bilgisi: çekirdek sayısı, mimari, model adı.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### _ram_ogren()

**Ne işe yarar:** RAM: toplam ve kullanılabilir (KB), sınıf etiketi.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### _disk_ogren()

**Ne işe yarar:** Bağlı dosya sistemleri: bağlama noktası, toplam/kullanılan GB, tip.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### _ag_ogren()

**Ne işe yarar:** Ağ arayüzleri: ad, durum, IP (varsa). MAC hash'lenir (gizlilik).

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### _guc_ogren()

**Ne işe yarar:** Güç kaynağı: batarya var mı? → laptop/masaustu/sunucu tahmini.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### _dagitim_ogren()

**Ne işe yarar:** Dağıtım adı ve sürümü: /etc/os-release'den.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### _kurulu_paket_sayisi()

**Ne işe yarar:** dpkg ile kaç paket kurulu.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### _servis_haritasi()

**Ne işe yarar:** Çalışan systemd servisleri → liste.

systemctl list-units --type=service --state=running çıktısını
ayrıştırır. Organizma "bu makinede nginx, postgresql, sshd çalışıyor"
bilgisini taşır — SERVIS_SOR görevleri bu bağlamdan kazanır.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### _dinleyen_portlar()

**Ne işe yarar:** Açık portlar: ss -tlnp çıktısından. Dışa açık servisler.

Organizma "bu makine hangi portları dinliyor" bilir —
güvenlik bağlamı (AG_SOR/BENI_TARA ile bağlantılı).

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### ogren()

**Ne işe yarar:** Sistemi tamamen öğren → sözlük döndür (diske YAZMAZ).

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### kaydet()

**Ne işe yarar:** Atomik yaz: tmp → rename.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### yukle()

**Ne işe yarar:** Varsa oku, yoksa öğren ve kaydet. Her zaman sözlük döner.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### tazele()

**Ne işe yarar:** Dinamik alanları güncelle; sabit alanları (cpu, dagitim) koru.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### jeton()

**Ne işe yarar:** Beyin uyaran tokenı: 'makine:X86_8C_16GB_ssd' formatında.

Brain.stimulus()'a sistem= parametresiyle geçirilir. Böylece
organizma 'bu makinenin 8 çekirdeği var, 16GB RAM' bağlamıyla
karar verir ve görev seçimini buna göre öğrenir.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### _disk_ssd_mi()

**Ne işe yarar:** Kök disk SSD mi HDD mi? /sys/block üzerinden.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### ozet()

**Ne işe yarar:** İnsan okunabilir kısa özet (log/watch için).

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
