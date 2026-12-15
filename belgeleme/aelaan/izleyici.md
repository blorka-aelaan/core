# izleyici.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/aelaan/izleyici.py`
- **Açıklama:** Aelaan Dosya Beyini — bağımsız dosya izleme ve beyin modülü.

Her dosyanın SHA256 hash'i, boyutu, mtime, inode ve izinlerini kaydeder.
Önceki haliyle karşılaştırarak neyin değiştiğini, neyin eklendiğini veya
silindiğini Türkçe cümlelerle rapor eder.

YENİ ÖZELLİKLER (senden gelen talimatlara göre):
  * Bir dosya değiştiğinde sadece kayıt tutmaz, aynı zamanda "ne değişti,
    neden değişti, bu değişiklik ne kattı, hangi kod parçası bunu yaptı?"
    sorularını bekler.
  * Kod haritası: hangi dosya hangi kod parçasıyla ilişkilidir.
  * Kendi-tanımı statik değil: öğrendiklerine, yaptıklarına ve
    açıkladıklarına göre kendini yeniden yazar.
  * Açıklanmamış değişiklikler "bekleyenler" listesinde tutulur; raporda
    görünür ve kullanıcıdan açıklama istenir.

Kullanım::

    from aelaan.izleyici import AelaanBeyini
    beyin = AelaanBeyini()
    beyin.tarla(".")

    # Bir dosya değiştiğinde açıklama ekle:
    beyin.acikla_degisiklik(
        yol="aelaan/izleyici.py",
        neden="Yeni özellik eklendi: değişiklik açıklama sistemi",
        deger="Kullanıcıya neden değiştiğini sorabiliyor",
        kod_parcasi="AelaanBeyini.acikla_degisiklik",
    )

    print(beyin.bekleyen_aciklamalar())   # açıklanmayanlar
    print(beyin.kendi_tanimi())           # dinamik kendi-tanım

Kendi durumunu ``aelaan/beyin.json`` içinde, olay geçmişini
``aelaan/egitim.jsonl`` içinde saklar. Ana ``katalog.py`` sisteminden
bağımsızdır.

## Sınıflar (Classes)

### DosyaKaydi

**Ne işe yarar:** Tek bir dosyanın anlık görüntüsü.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_aelaan_izleyici

**Açık metodlar:**
- `degisti_mi`
- `farklar`
- `sozluk`


### Olay

**Ne işe yarar:** Bir dosya olay kaydı (egitim.jsonl'ye yazar).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_aelaan_izleyici

**Açık metodlar:**
- `satir`


### DegisiklikKaydi

**Ne işe yarar:** Bir dosya değişikliği ve kullanıcının verdiği açıklama.

``neden``, ``deger_eklemesi`` ve ``kod_parcasi`` alanları
kullanıcı tarafından ``acikla_degisiklik()`` ile doldurulur.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_aelaan_izleyici

**Açık metodlar:**
- `sozluk`


### KodParcasi

**Ne işe yarar:** Bir dosya ile ilişkilendirilen kod parçası (fonksiyon, sınıf, modül).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_aelaan_izleyici

**Açık metodlar:**
- `sozluk`


### AelaanBeyini

**Ne işe yarar:** Dosya izleme beyni.

``beyin_dosya`` ve ``egitim_dosya`` varsa onları kullanır; yoksa
sınıf sabitleriyle ``aelaan/`` altında çalışır.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_aelaan_izleyici

**Açık metodlar:**
- `tek_dosya_kaydi`
- `tarla`
- `acikla_degisiklik`
- `gozlem_kaydet`
- `bekleyen_aciklamalar`
- `kod_harita_ekle`
- `kod_parcalari`
- `dinamik_kendi_tanimi`
- `oneriyi_ekle`
- `oneriyi_uygula`
- `rapor_metni`
- `rapor_et`
- `kendi_tanimi`
- `dosya_gecmisi`

**Özel metodlar:**
- `__init__`
- `_yukle`
- `_kod_haritasi_yukle`
- `_kaydet`
- `_dosya_kaydi_sozluk`
- `_degisiklik_sozluk`
- `_kod_haritasi_kaydet`
- `_sozluk_yukle`
- `_sozluk_kaydet`
- `_ayar_yukle`
- `_ayar_kaydet`
- `_kod_parcasi_sozluk`
- `_olay_yaz`
- `_def_degisiklik_analiz_et`
- `_envanter_kur`
- `_guncelle_aday_terimler`


## Fonksiyonlar (Functions)

### _gorele_yol()

**Ne işe yarar:** Mutlak yolu KOK'a göre relative yapar. Taşınabilir kalıcı saklama için.

Zaten göreli gelen yol KOK'a göre yazılmıştır; çalışma dizinine göre
çözülmez (aksi halde `aelaan/` içinden çalışınca her yüklemede başa bir
`aelaan/` daha eklenir).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_aelaan_izleyici

### _mutlak_yol()

**Ne işe yarar:** Göreli yolu KOK'a göre mutlak yapar.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_aelaan_izleyici

### simdi_iso()

**Ne işe yarar:** Şu anki UTC zamanı ISO 8601 biçiminde.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_aelaan_izleyici

### hash_dosya()

**Ne işe yarar:** Dosyanın SHA256 hash'ini döndürür; okunamazsa ``None``.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_aelaan_izleyici

### _sinif_def_say()

**Ne işe yarar:** (class sayısı, def sayısı); imza.imzalar() ile aynı yoldan gezer,
böylece sinif + def == len(imzalar) olur.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_aelaan_izleyici

### dosya_turu()

**Ne işe yarar:** 'dosya', 'klasor' veya 'sembolik' döndürür.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_aelaan_izleyici

### _main()

**Ne işe yarar:** Komut satırı girişi: klasörü tarar, bayrağa göre çıktı verir, çıkış kodu döndürür.

--rapor Türkçe raporu, --kendi-tanimi dinamik kendi-tanımı, --bekleyen açıklaması
bekleyen değişiklikleri, --kod-harita kod haritasını yazdırır. Bayrak yoksa
yeni/değişen/silinen sayılarını içeren kısa bir özet basar.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_aelaan_izleyici
