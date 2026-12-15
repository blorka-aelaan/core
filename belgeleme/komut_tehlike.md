# komut_tehlike.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/komut_tehlike.py`
- **Açıklama:** komut_tehlike.py — Komut tehlike skoru tahmini modeli.

Komut adı + zarar profili → tehlike skoru (0..1) tahmini.
Organizma komutu çalıştırmadan önce bu modeli sorar:
    "bu komutu çalıştırırsam ölürüm mü?" → uygula / bekle / iptal

Öğrenme: veri seti (data/komut_zarar.jsonl) üzerinden delta öğrenmesi.
Kayıt: zeka/komut_tehlike.json (atomik).

Özellik uzayı:
  - komut=<isim>            (tekil komut kimliği)
  - zarar=<tip>             (dosya_silme, disk_yazma, sistem_kontrolu, ...
  - enerji=<kova>           (enerji_etkisi kova: -100, -70, ..., -10)
  - uzunluk=<kisa/orta/uzun> (komut adı uzunluğu)
  - kategori=<tip>          (zarar_tipi'nin ilk bölümü)
  - tip=<READ/EXEC/MODIFY/NETWORK> (komut tipi haritası + prefix/keyword)

Tahmin = global_ortalama + aktif özelliklerin delta ortalaması.
Hedef = olum_olasiligi (gerçekte bu komut ne kadar ölütür).

--help öğrenme (süreç sınırı, tip refine, ilk-keşif ödülü)
Model, yardım bayraklarını sabit sistem PATH'inde (stdin=DEVNULL,
start_new_session, killpg, 8KB limit) çalıştırır. Yardım çıktısı
bulunması yeterlidir; "Usage:"/"Kullanım:" satırları atlanır.
Help metnindeki keyword'ler word-boundary regex ile komut tipini
refine eder. save() her 500 tik + finally'de çağrılır.

Kullanım:
    m = KomutTehlike(); m.load()
    skor = m.tahmin(komut="rm", zarar_tipi="dosya_silme",
                    enerji_etkisi=-60, olum_olasiligi=0.9)
    # skor ≈ 0.9 → çok tehlikeli

## Sınıflar (Classes)

### KomutTehlike

**Ne işe yarar:** Delta öğrenmeli komut tehlike skoru modeli.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan

**Açık metodlar:**
- `ogren`
- `tahmin`
- `help_ogren`
- `help_acikla`
- `save`
- `load`

**Özel metodlar:**
- `__init__`
- `_help_calistir`
- `_help_keywordler`


## Fonksiyonlar (Functions)

### _help_tip_from_text()

**Ne işe yarar:** Help metnindeki anahtar kelimilerden komut tipini refine eder.

Word-boundary kontrolü: "format" in "information" gibi false positive'ler
önlenir (regex \b). Metinde NETWORK/MODIFY/EXEC keyword'leri varsa onu döner,
yoksa None → _komut_tipi() haritasından varsayılan.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan

### _komut_tipi()

**Ne işe yarar:** Komutu sınıflandır: READ / EXEC / MODIFY / NETWORK.

1) Tam eşleşme: 450+ komut haritası _KOMUT_TIPLERI
2) Prefix: mkfs.ext4 → mkfs → MODIFY, iptables-restore → NETWORK
3) Keyword in name: dpkg-reconfigure → dpkg → MODIFY
4) Varsayılan: READ (en güvenli)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan

### _kova()

**Ne işe yarar:** Değeri verilen sınırlar listesine göre kova anahtarına çevirir.

sinirlar büyükten küçüğe sıralıdır; değere en yakın üst sınır seçilir.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan

### ozellikler()

**Ne işe yarar:** Komut ve zarar profilinden özellik anahtarları üretir.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan

### satir_oku()

**Ne işe yarar:** Veri setinden satır okuyup (özellikler, hedef) listesi döner.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan

### egit()

**Ne işe yarar:** Veri setinden modeli eğitir. adet=None → tüm veri kullanılır.

epoch: kaç kez tekrarlanarak eğitileceği (tekrarla öğrenme).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan

### egit_komut_ayrik()

**Ne işe yarar:** Komut bazlı hold-out: aynı komut hem eğitimde hem testte olmaz.

Bu sayede model 'rm'yi görmüş olsa bile 'rmdir' gibi görünmediği
komutu da tehlike olarak değerlendirebilir (genelleme testi).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan

### degerlendir()

**Ne işe yarar:** MAE ve eşik üzeri doğru karar oranı döner.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan
