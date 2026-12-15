# golge.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/golge.py`
- **Açıklama:** golge.py — AELAAN eylem kapısı: gölge modu + sert koruma duvarı.

Saf stdlib, Python 3.8+. Beynin ürettiği her komut buradan geçer.
Komutlar KABUK OLMADAN (argv ile) çalıştırılır; yalnız `|` borusu desteklenir
ve parçalar tek tek denetlenip birbirine bağlanır.

SINIFLAR
  okuma   salt okuma (ls, wc, pgrep, find ...)
  yikici  durum değiştirir veya tanınmıyor (varsayılan: reddet)
  yasakli  sert duvar: korunan süreç/servis/ağ/yol → H0D0R modda çalışmaz

MODLAR (AELAAN_MOD ortam değişkeni veya Kapi(mod=...)); geçersiz değer → kuru
  kuru    hiçbir şey çalışmaz, hepsi loglanır
  golge   yalnız okuma çalışır (varsayılan); yıkıcı komutlar "atlandı" diye loglanır
  tam     okuma + yıkıcı çalışır; yasaklı asla

SONUÇ ALANLARI
  engel    True → YASAKLI (politika ihlali önerisi) → beyne ceza vermek için bunu kullan
  atlandi  True → mod gereği çalıştırılmadı (gölgede yıkıcı) → CEZA VERME, yalnız ölç
  calisti  komut gerçekten çalıştı (çıkış kodu ne olursa olsun)
  cikti    stdout (çalıştıysa; hatalı çıkışta da döner)
  hata     stderr (çalıştıysa)
  rc       çıkış kodu

ENTEGRASYON (eylem katmanında subprocess çağrısının yerine):
    from golge import Kapi
    kapi = Kapi()
    s = kapi.calistir({"komut": cmd, "hedef": "SUREC_SAY",
                       "sebep": "enerji yüksek", "skor": 1.2})
    if s["engel"]:
        ...                       # örn. odul = -5
    elif s["calisti"]:
        gozlem = s["cikti"], s["hata"], s["rc"]

KULLANIM
    python3 golge.py test
    python3 golge.py incele [--en-fazla 30]
    python3 golge.py rapor  [--min-n 60] [--esik 0.93]

SINIR: Bu bir komut filtresidir, sandbox değildir. Gerçek yalıtım için AELAAN'ı
sudo'suz ayrı bir kullanıcıyla çalıştırın; bu duvar ikinci katmandır.

## Sınıflar (Classes)

### Kapi

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan, test_golge_arsiv, test_kullan

**Açık metodlar:**
- `calistir`

**Özel metodlar:**
- `__init__`


## Fonksiyonlar (Functions)

### _atalar()

**Ne işe yarar:** Kendi süreç ağacının üst süreçleri (terminal/oturum) → korunur.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan, test_golge_arsiv, test_kullan

### korunan_surecler()

**Ne işe yarar:** Canlı korunan süreçler: [(pid, comm, cmdline)]. Salt okuma (/proc).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan, test_golge_arsiv, test_kullan

### korunan_pid_kumesi()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan, test_golge_arsiv, test_kullan

### _tokenle()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan, test_golge_arsiv, test_kullan

### _kalip_ve_bayrak()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan, test_golge_arsiv, test_kullan

### _yol_korunan()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan, test_golge_arsiv, test_kullan

### _birim_adi()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan, test_golge_arsiv, test_kullan

### _seg()

**Ne işe yarar:** Tek komutun (jeton listesi) s1n1f1: (sinif, neden).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan, test_golge_arsiv, test_kullan

### _plan()

**Ne işe yarar:** Komutu ayrıştır + sınıfla. Döner: sınıf, neden, segs, çalıştırılabilir.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan, test_golge_arsiv, test_kullan

### siniflandir()

**Ne işe yarar:** Döner: (sınıf, neden). Öncelik: yasaklı > yıkıcı > okuma.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan, test_golge_arsiv, test_kullan

### _calistir_boru()

**Ne işe yarar:** Parçaları Popen ile bağla. Döner: (rc, stdout, stderr). Kabuk kullanılmaz.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan, test_golge_arsiv, test_kullan

### wilson_alt()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan, test_golge_arsiv, test_kullan

### _oku_jsonl()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan, test_golge_arsiv, test_kullan

### _log_tum()

**Ne işe yarar:** Canlı log + arşivler (zaman sırası).

main.py golge_log.jsonl'yi boyut eşiğinde arsiv/ altına taşır;
incele/rapor yalnızca canlı dosyayı okursa tarihi görmez. Arşiv
adayları journal.arsivle desenindedir: arsiv/golge_log_*.jsonl.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan, test_golge_arsiv, test_kullan

### cmd_incele()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan, test_golge_arsiv, test_kullan

### cmd_rapor()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan, test_golge_arsiv, test_kullan

### cmd_test()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan, test_golge_arsiv, test_kullan

### main()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan, test_golge_arsiv, test_kullan
