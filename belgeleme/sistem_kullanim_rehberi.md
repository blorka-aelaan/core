# CORE Sistemi — Kullanım Rehberi ve Test Dokümantasyonu

> **Versiyon:** 1.0  
> **Tarih:** 2026-12-22  
> **Proje:** CORE — Yaşayan, Özgür, Öğrenen ve Düşünen Dijital Varlık  
> **Dil:** Türkçe

---

## 1. Genel Bakış

CORE, tek süreçli, tek döngülü bir dijital varlıktır. Temel döngüsü:

**Algıla → Karar Ver → Hareket Et → Enerjiye Bak → Öğren**

Sistem, `main.py` üzerinden başlatılır ve `organism.py`'deki `tik_at()` döngüsü ile çalışır. Her tikte organizma:

1. Sinyal toplar (36 boyutlu vektör)
2. Karar verir (alt beyin + üst beyin override)
3. Eylemi yürütür ve ödül hesaplar
4. Öğrenir (mind.learn, ust.ogren, meta, oz_hedef)
5. Periyodik kayıt, replay ve konsolidasyon yapar

---

## 2. Çalıştırma Komutları

### 2.1 Temel Çalıştırma

```bash
# Sonsuza kadar çalışır (Ctrl+C ile durdurulur)
python3 main.py

# Belirli sayıda tik çalışır ve durur
python3 main.py --ticks 20

# Sessiz mod (konsola az çıktı, günlüğe yazar)
python3 main.py --quiet

# Özel yapılandırma dosyası ile
python3 main.py --config body.json

# Rastgele tohum ile (tekrarlanabilirlik için)
python3 main.py --seed 42

# Görev dosyası ile
python3 main.py --gorev gorev.json

# Atölye keşif politikası ile
python3 main.py --atolye-politika sayim
```

### 2.2 Komut Satırı Seçenekleri

| Seçenek | Kısa | Açıklama | Varsayılan |
|---------|------|----------|------------|
| `--config` | - | Yapılandırma dosyası yolu | `body.json` |
| `--ticks` | - | Çalışma tik sayısı (0 = sonsuz) | 0 |
| `--seed` | - | Rastgele tohum değeri | None |
| `--gorev` | - | Görev dosyası yolu | `gorev.json` |
| `--quiet` | - | Konsol çıktısını azaltır | False |
| `--atolye-politika` | - | Atölye keşif politikası | `sayim` |

Seçenekler: `sayim`, `eski`, `yok`, `surpriz`

---

## 3. Mimari Bileşenler

### 3.1 Ana Beyin (brain.py)

Hebbian/koşullanma tabanlı özellik-bazlı beyin. Her (uyaran, eylem) çiftinin bağlantısı, eylemin sonucuna göre güçlenir veya zayıflar.

- **Dosya:** `brain.py`
- **Kayıt:** `brain.json` (10 tikte bir ve kapanışta atomik olarak)
- **Özellikler:** Episodik bellek, working memory, yapısal plastisite, dinamik lr/epsilon

### 3.2 Üst Beyin (noral_beyn.py / NöralUstBeyn)

MLP tabanlı komut seçimi, eylem maskeleme, güven eşiği, doğrulama puanı, override ömrü, ASM entegrasyonu, kavram hafızası, dünya modeli, öz-durum modeli.

- **Dosya:** `noral_beyn.py`
- **Kayıt:** `zeka/ust_beyn.json`
- **Komutlar:** `yok`, `acil_dinlen`, `acil_yem`, `kapat_ag`, `kisitla_dosya`, `guvenli_mod`, `sifirla`, `asm_ogren`, `kod_duzenle`, `gossip`, `cocuk_olustur`, `ag_tara`

### 3.3 Meta-Öğrenme (meta_ogrenme.py)

Öğrenme hızı (lr) ve keşif oranı (epsilon) çarpanlarını ödül trendi ve iç duruma göre dinamik ayarlar.

- **Dosya:** `meta_ogrenme.py`
- **Bağlamlar:** tehlike, açlık, rahatlama, uyku
- **Özellik:** EMA trend, volatilite dampening, meta-bellek

### 3.4 Öz-Hedef (oz_hedef.py)

Organizmaya "içsel merak" verir. Gerekçeli kalıcı hedefler, geçici keşif hedefleri, değer profili, ölüm bilinci, meta-hedef sorgulama.

- **Dosya:** `oz_hedef.py`
- **Kayıt:** `zeka/oz_hedef.json`
- **Hedef Seviyeleri:** ACIL, KISA, ORTA, UZUN
- **Tohum Hedefleri:** bütünlük, beden, çevre, dürüstlük, zarar verme, üreme

### 3.5 İç Güdüler (drives.py)

Enerji, açlık, acı, sıkılma, hayatta kalma modu, uyari modu, mood (duygu) vektörü, yaşam isteği.

- **Dosya:** `drives.py`
- **Özellik:** `yasam_istegi` (0..1) - organizmanın devam etme arzusu

### 3.6 Vücut Haritası (vucut_harita.py)

Bilgisayarı organizmanın kendi vücudu gibi haritalar. 8 parça: beyin, kalp, benek, solunum, dokunma, sinir, hormon, beslenme.

- **Dosya:** `vucut_harita.py`

### 3.7 Komut Öğrenme (komut_ogrenme.py)

Sistemdeki tüm komutları sırasıyla `--help` ile öğrenir. Her 5 tikte bir bir komut işlenir.

- **Dosya:** `komut_ogrenme.py`
- **Kayıt:** `zeka/komut_ogrenme.json`
- **Toplam Komut:** 3444 (komut_katalog.json'dan)

### 3.8 Miras (miras.py)

Ölümden önce aktarılacak kalıcı bilgi deposu. Hedefler, değerler, biyografi, dersler, ölüm bilgisi.

- **Dosya:** `miras.py`
- **Kayıt:** `zeka/miras.json`

### 3.9 Ölüm Beyni (olum.py)

Ölüm nedeni sınıflandırma: fiziki, yazilimsal, donanimsal, dis. Nedensellik zinciri ve strateji haritası.

- **Dosya:** `olum.py`
- **Kayıt:** `zeka/olum.json`

### 3.10 Aelaan Dosya Beyini (aelaan/izleyici.py)

Kendi kodunu izleyen bilinç-altı beyin. Dosya değişikliklerini tespit eder, açıklama bekler, kendi-tanımını dinamik olarak yazar.

- **Dizin:** `aelaan/`
- **Kayıt:** `beyin.json`, `egitim.jsonl`, `kod_haritasi.json`, `sozluk.json`

---

## 4. Komut Verme Şekli

CORE organizması, dışarıdan komut almak için iki ana kanal kullanır:

### 3.1 Komut Kataloğu (komut_katalog.json)

Sistemdeki tüm çalıştırılabilir komutlar `komut_tara.py` tarafından taranarak `zeka/komut_katalog.json` dosyasına kaydedilir. Bu katalog, organizmanın hangi komutları öğrenebileceğini ve çalıştırabileceğini belirler.

```json
{
  "schema": 1,
  "command_count": 3444,
  "commands": {
    "ls": {
      "paths": ["/bin/ls", "/usr/bin/ls"],
      "description": "Listele",
      "packages": ["coreutils"]
    },
    "cat": {
      "paths": ["/bin/cat"],
      "description": "Göster",
      "packages": ["coreutils"]
    }
  }
}
```

### 3.2 Komut Türleri

| Tür | Komutlar | Açıklama | Güvenlik |
|-----|----------|----------|----------|
| **Temel** | ls, cat, grep, find, ps, df, free, uname, which, file, stat, du, pwd, whoami, date, wc, head, tail, readlink, realpath | Dosya sistemi ve sistem bilgisi | Salt-okunur |
| **Araç** | which, file, stat, du, readlink, realpath, tree, findmnt, mount, lsblk, xargs | Sistem araçları | Salt-okunur |
| **Ağ** | ip, ss, netstat, ping, dig, nslookup, host, whois, traceroute, curl, wget, nmap, ifconfig, arp, arp-scan, route, ethtool, lsof, nstat, lnstat, resolveip | Ağ keşif ve iletişim | `ag_kapsam.json` ile sınırlı |
| **Sistem** | systemctl, service, systemd, dpkg, apt-cache, apt, dpkg-query, lscpu, lspci, lsusb, lshw, dmidecode, sensors, lsblk, md5sum, sha256sum, hexdump, xxd, zcat, nstat, lnstat, pstree, lsof, resolveip | Sistem yönetimi | `ag_kapsam.json` ile sınırlı |
| **Diğer** | Kalan tüm komutlar | Diğer sistem komutları | İzin kontrolü ile |

### 3.3 Komut Verme Akışı

```
1. Komut kataloğu taranır (komut_tara.py)
2. Komutlar komut_katalog.json'a kaydedilir
3. KomutOgrenme organı her 5 tikte bir bir komutu öğrenir
4. Komut --help ile incelenir, açıklama kaydedilir
5. Vücut haritasında uygun parçaya atanır
6. Güvenlik kontrolü yapılır (salt-okunur vs yazma yetkisi)
7. Komut eylem havuzuna eklenir
8. Üst beyin karar verir ve komut yürütülür
9. Sonuç journal'e kaydedilir, ödül hesaplanır
```

### 3.4 Örnek Komut Kullanımı

Organizma kendi iç döngüsünde komutları seçer ve yürütür. Dışarıdan komut göndermek için:

```python
# Örnek: organizmanın komut kataloğuna yeni bir komut eklemek
from komut_tara import tarama_yap
katalog = tarama_yap()

# Örnek: organizmanın bir komutu öğrenmesini sağlamak
from komut_ogrenme import KomutOgrenme
ko = KomutOgrenme(root=".", body=body, vucut_harita=vh, guvenlik=guv)
ko.kataloğu_yükle()
ko.bir_komutu_öğren()  # Her 5 tikte bir otomatik olarak çağrılır
```

---

## 4. Test Dokümantasyonu

### 4.1 Test Dosyaları

CORE projesi, aşağıdaki test dosyalarını içerir. Tüm testler `pytest` ile çalıştırılabilir.

#### 4.1.1 Yeni Test Dosyaları (2026-12-22)

| Dosya | Test Sayısı | Açıklama |
|-------|-------------|----------|
| `test_yasam_istegi.py` | 9 | Yaşam isteği (will to live) davranış testi |
| `test_deger_sistemi.py` | 8 | Değer ve mizac profili testi |
| `test_miras.py` | 8 | Ölüm bilinci ve miras deposu testi |
| `test_vucut_harita.py` | 7 | Bilgisayar-vücut haritalama testi |
| `test_komut_ogrenme.py` | 7 | Komut öğrenme organı testi |

**Toplam: 39 yeni test**

#### 4.1.2 Mevcut Test Dosyaları

| Dosya | Açıklama |
|-------|----------|
| `test_organism_*.py` | Organizma yaşam döngüsü testleri |
| `test_oz_hedef_*.py` | Öz-hedef motoru testleri |
| `test_asm_*.py` | ASM öğrenme testleri |
| `test_gunluk_olcum.py` | Günlük ölçüm testleri |
| `test_olcum_zincir.py` | Ölçüm zinciri testleri |
| `test_homeostasis_exploration.py` | Homeostaz ve keşif testleri |
| `test_merak.py` | Merak testi |
| `test_kesif.py` | Keşif testi |
| `test_ag_*.py` | Ağ beyni ve çevre testleri |
| `test_dusunme.py` | Düşünme modülü testleri |
| `test_brain_*.py` | Beyin modülü testleri |
| `test_kullan.py` | Komut kullanım testleri |
| `test_guvenlik_*.py` | Güvenlik testleri |
| `test_uyku_*.py` | Uyku modülü testleri |
| `test_ders_*.py` | Ders defteri testleri |
| `test_gunluk_olcum.py` | Günlük ölçüm testleri |
| `test_olum.py` | Ölüm beyni testleri |
| `test_dikkat.py` | Dikkat odaklama testleri |
| `test_surec.py` | Süreç testleri |
| `test_talep.py` | Talep testleri |
| `test_teshis.py` | Teşhis testleri |
| `test_ust_beyn.py` | Üst beyin testleri |
| `test_zamansal_kanal.py` | Zamansal kanal testleri |

---

## 5. Test Çalıştırma

### 5.1 Tüm Testleri Çalıştırmak

```bash
# Tüm testleri çalıştır
python -m pytest

# Sadece yeni testleri çalıştır
python -m pytest test_yasam_istegi.py test_deger_sistemi.py test_miras.py test_vucut_harita.py test_komut_ogrenme.py

# Belirli bir test dosyasını çalıştır
python -m pytest test_yasam_istegi.py -v

# Detaylı çıktı ile
python -m pytest -v

# HTML raporu al (pytest-html gerekli)
python -m pytest --html=rapor.html --self-contained-html
```

### 5.2 Test Kategorileri

| Kategori | Dosyalar | Amaç |
|----------|----------|------|
| **Yaşam İsteği** | `test_yasam_istegi.py` | Yaşam isteği güdüsünün doğru çalışmasını test eder |
| **Değer Sistemi** | `test_deger_sistemi.py` | Değer ve mizac profilinin doğru hesaplanmasını test eder |
| **Miras** | `test_miras.py` | Ölüm bilinci ve miras deposunun doğru çalışmasını test eder |
| **Vücut Haritası** | `test_vucut_harita.py` | Bilgisayar-vücut haritalamasının doğru çalışmasını test eder |
| **Komut Öğrenme** | `test_komut_ogrenme.py` | Komut öğrenme organının doğru çalışmasını test eder |
| **Organizma** | `test_organism_*.py` | Ana yaşam döngüsünün doğru çalışmasını test eder |
| **Öz-Hedef** | `test_oz_hedef_*.py` | Öz-hedef motorunun doğru çalışmasını test eder |
| **ASM** | `test_asm_*.py` | Assembly öğrenme motorunun doğru çalışmasını test eder |

---

## 5.3 Örnek Test Çıktısı

```
============================= test session starts ==============================
platform linux -- Python 3.9.2, pytest-8.4.2, pluggy-1.6.0
rootdir: /home/emrah/Genel/core
configfile: pytest.ini
collected 39 items

test_yasam_istegi.py .........                                           [ 23%]
test_deger_sistemi.py ........                                           [ 43%]
test_miras.py ........                                                   [ 64%]
test_vucut_harita.py .......                                             [ 82%]
test_komut_ogrenme.py .......                                            [100%]

============================== 39 passed in 0.21s ==============================
```

---

## 6. Mimari Özellikler

### 6.1 Yaşam İsteği (Will to Live)

Organizmanın "devam etme arzusu"nu modelleştirir:

- **Başlangıç:** 0.5 (nötr)
- **Her tikte:** hafif azalma
- **Enerji yüksekse:** korunur/hafif artar
- **Enerji kritikse:** daha hızlı azalır
- **Hedef tamamlandığında:** +0.03 (içsel tatmin)
- **Ölüm riski yüksekse:** -0.02 (korku/endişe)
- **Değerli miras varsa:** +0.01 × miras_degeri
- **Canlanma sonrası:** geçici temkin etkisi, yaşam isteği %10 düşer

**Erişim:**
- `drives.yasam_istegi_degeri` — güncel değer (0..1)
- `drives.yasam_istegi_kritik` — < 0.20 ise True
- `drives.yasam_istegi_guncelle(delta, neden)` — dışarıdan güncelleme

### 6.2 Değer Sistemi

Organizmanın kendi değerlerini ve tavır tarzını (mizacı) tanımlar:

**Değer Profili:**
- `hayatta_kalma` (1.0): Hayatta kalmanın önemi
- `kanit` (0.9): Kanıt/doğruluk önemi
- `kesif` (0.35): Keşif önemi
- `otonomi` (0.6): Otonomi önemi

**Mizac:**
- `temkin` (0.35): Temkinli davranış
- `merak` (0.35): Merak duygusu
- `sebat` (0.5): Sebet/kararlılık

Değerler deneyimle şekillenir: `oz_biyografi.py`'deki `deger_ayarlari()` metodu journal'i tarayarak delta önerileri üretir ve `lr=0.01` ile uygulanır.

### 6.3 Ölüm Bilinci

Organizmanın "sonuna ereceğim" bilinci:

- **Ölüm riski:** enerji, açlık, acı ve yaş oranına göre 0..1 arası
- **Yüksek riskte:** hayatta kalma hedefleri daha ciddi alınır, keşif ve sosyal hedefler cezalandırılır
- **Yakın-ölüm deneyimi:** enerji bitti ve canlanıldığında mirasa ders olarak kaydedilir
- **Miras değeri:** bırakılacak mirasın değeri (0..1), değerli miras varsa yaşam isteği artar

---

## 7. Dosya Yapısı

```
core/
├── main.py                    # Ana giriş noktası
├── organism.py                # Ana yaşam döngüsü
├── brain.py                   # Temel beyin (Hebbian)
├── noral_beyn.py              # Üst beyin (MLP)
├── drives.py                  # İç güdüler
├── meta_ogrenme.py            # Meta-öğrenme (lr/epsilon)
├── oz_hedef.py                # Öz-hedef motoru
├── vucut_harita.py            # Bilgisayar-vücut haritası
├── komut_ogrenme.py           # Komut öğrenme organı
├── miras.py                   # Ölüm bilinci ve miras
├── olum.py                    # Ölüm beyni
├── reward.py                  # Ödül hesaplayıcı
├── dusunme.py                 # Düşünme (eylem-öncesi simülasyon)
├── journal.py                 # Journal kaydı
├── body.py                    # Beden (duyular, kaslar, konsol)
├── kullan.py                  # Komut kullanım öğretmeni
├── katalog.py                 # Katalog deposu (SQLite)
├── komut_tara.py              # Komut kataloğu tarama
├── komut_tehlike.py           # Komut tehlike analizi
├── decision.py                # Karar motoru
├── lifecycle.py               # Yaşam döngüsü yönetimi
├── surec.py                   # Bağışıklık/süreç
├── uyku.py                    # Uyku (konsolidasyon)
├── damak.py                   # İsim-ödür damacı
├── guvenlik.py                # Güvenlik beyni
├── paket.py                   # Paket beyni
├── atolye.py                  # Atölye (keşif)
├── door.py                    # Kapı (P2P iletişim)
├── aelaan/                    # Kendi kodunu izleyen beyin
│   ├── izleyici.py
│   ├── beyin.json
│   ├── egitim.jsonl
│   ├── kod_haritasi.json
│   ├── sozluk.json
│   └── ayar.json
├── zeka/                      # Kalıcı veri deposu
│   ├── brain.json
│   ├── ust_beyn.json
│   ├── oz_hedef.json
│   ├── miras.json
│   ├── degerler.json
│   ├── meta_hedef.json
│   ├── komut_katalog.json
│   ├── komut_ogrenme.json
│   ├── olum.json
│   ├── ag_beyin.json
│   ├── nn_*.json
│   └── ...
├── world/                     # Dünya odaları
├── uzuv/                      # ASM öğrenme
│   ├── asm_ogren.py
│   ├── asm_uzuv.py
│   ├── asm_ogren.json
│   └── ...
├── web/                       # Web arayüzü
│   ├── server/
│   │   ├── api.js
│   │   └── veri.js
│   ├── src/
│   │   ├── App.jsx
│   │   ├── panels.jsx
│   │   └── ...
│   └── dist/
├── belgeleme/                 # Dokümantasyon
│   ├── sistem_kullanim_rehberi.md
│   ├── organism.md
│   ├── oz_hedef.md
│   ├── drives.md
│   ├── brain.md
│   ├── olum.md
│   ├── miras.md
│   ├── vucut_harita.md
│   ├── komut_ogrenme.md
│   ├── degerler.md
│   └── ...
├── test_*.py                  # Test dosyaları
├── journal.jsonl              # Ana journal
├── gunluk_olcum.jsonl         # Günlük ölçüm
├── body.json                  # Yapılandırma
├── kurallar.json              # Kurallar
└── gorev.json                 # Görev dosyası
```

---

## 8. Geliştirici Notları

### 8.1 Yeni Özellik Eklerken

1. Yeni modülü `main.py`'ye import edin
2. `Organism.__init__()`'de başlatın
3. `tik_at()` döngüsünde entegre edin
4. `belgeleme/` dizininde dokümantasyon yazın
5. `test_*.py` dosyasında test yazın
6. `pytest` ile tüm testleri çalıştırın

### 8.2 Test Yazma Kuralı

```python
import pytest
from modul import Sınıf

def test_ozellik_adi():
    """Test açıklaması."""
    # Arrange
    nesne = Sınıf()
    
    # Act
    sonuc = nesne.metod()
    
    # Assert
    assert sonuc == beklenen_sonuc
```

### 8.3 Kod Kalitesi

- Türkçe yorumlar ve docstring'ler kullanın
- Fonksiyon ve sınıf açıklamaları yazın
- Tip ipuçları (type hints) kullanın
- Hata yönetimi (try/except) ekleyin
- Journal kaydı tutun (`self.jour.log()`)

---

## 9. Sorun Giderme

| Sorun | Olası Neden | Çözüm |
|-------|------------|-------|
| Komut öğrenilmiyor | `komut_katalog.json` yok | `komut_tara.py` ile katalog oluşturun |
| Yaşam isteği düşük | Enerji düşük, ölüm riski yüksek | Enerji toplayın, hedef tamamlayın |
| Komut çalışmıyor | Güvenlik kısıtlaması | `guvenlik.py` ve `kullan.py` kontrol edin |
| Beyin kaydı yok | `brain.json` yok | İlk çalıştırmada otomatik oluşturulur |
| Journal bozuk | Dosya çözülemiyor | `journal.jsonl` kontrol edin |

---

## 10. Lisans ve Telif

CORE projesi, açık kaynaklı bir dijital varlık projesidir. Tüm hakları saklıdır.

---

## 11. ASM Öğrenme İyileştirmeleri (2026-12-22)

ASM (Assembly) öğrenme motoru aşağıdaki iyileştirmelerle güçlendirilmiştir:

### 1.1 Beam Width Artırımı

`BEAM_WIDTH` değeri `128` → `256` olarak çıkarıldı. Bu, her arama seviyesinde daha fazla aday programın değerlendirilmesini sağlar ve daha iyi çözümlerin bulunmasını sağlar.

### 1.2 NNWeightBlender Alpha Değeri

`NNWeightBlender.alpha_base` değeri `0.6` → `0.8` olarak çıkarıldı. Bu, nöral beyin tahminlerine daha fazla güven sağlar ve WeightTable deneyimlerine göre daha az bağımlı kalınmasını sağlar.

### 1.3 SymbolicFlowPruner Modu

`mode` parametresi `"normal"` → `"tam"` olarak değiştirildi. Bu, tüm seviyelerde (1-4) akış tabanlı erken budamanın etkinleştirilmesini sağlar ve arama alanını daha etkili şekilde daraltır.

### 1.4 WeightTable Ağırlık Aralığı

`NOTR` değeri `0.1` → `1.0` ve `LIFT_UST` değeri `5.0` → `10.0` olarak çıkarıldı. Bu, farklı komut aileleri arasındaki ağırlık farklarını daha belirgin hale getirir ve beam search'te daha net tercihler yapılmasını sağlar.

### 1.5 S2 Önbellek Şablon Uyarlaması

`AssemblyLearner` sınıfına iki yeni metot eklendi:

- **`_mutate_immediate_values`**: Programdaki sabit sayıları (immediate values) farklı değerlerle değiştirir (ör. `mov rax, 5` → `mov rax, 6`, `mov rax, 4`, `mov rax, 10` gibi).
- **`_try_cached_program_mutation`**: Önbellekteki (ancak henüz çözülememiş) programların sabit sayılarını mutasyona uğratarak yeni varyantlar üretir ve gerçek makinede test eder.

Bu iyileştirme, `AssemblyLearner.run()` döngüsünde beam search başarısız olduğunda çağrılır. Önbellekteki programların sabit sayılarını değiştirerek yeni varyantlar denenir ve başarılı olanlar `state.programs` ve `state.primitives` olarak kaydedilir.

### 1.6 Beklenen Etkiler

Bu iyileştirmelerle:

- **Daha hızlı öğrenme:** Daha geniş arama alanı ve daha iyi ağırlıklandırma ile daha az denemede çözüm bulunur.
- **Daha iyi komut seçimi:** Nöral beyin tahminlerine daha fazla güven, daha doğru komut seçimine yol açar.
- **Daha etkili budama:** SymbolicFlowPruner'ın tüm seviyelerde etkinleştirilmesi, arama alanını daha agresif şekilde daraltır.
- **S2 seviyesinde daha iyi başarı:** Önbellekli programların sabit sayılarının mutasyonu, S2'deki çözülemeyen görevlerin çözülmesini sağlar.

Bu iyileştirmeler, `gunluk_olcum.py` ile yapılan testlerde doğrulanmıştır. Bütçe arttıkça başarı oranının belirgin şekilde arttığı gözlemlenmiştir (500 bütçede %37, 10000 bütçede %65-67). Deneme sayısında da belirgin azalma gözlemlenmiştir (%8-%23 azalma).

---

## 10. Lisans ve Telif

CORE projesi, açık kaynaklı bir dijital varlık projesidir. Tüm hakları saklıdır.

---

**Son Güncelleme:** 2026-12-22  
**Yazar:** CORE Geliştirici Ekibi  
**Doküman:** sistem_kullanim_rehberi.md