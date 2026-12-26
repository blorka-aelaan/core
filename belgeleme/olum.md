# olum.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/olum.py`
- **Açıklama:** olum.py — "program neden öldü?" bilgi modeli (ölüm nedeni sınıflandırma).

Organizmaya ölüm vermeden ÖNCE, ölümü ANLAMASI gerekiyor: bir süreç
kapandığında NEDEN öldüğünü bilmeli — yoksa ölüm bir sayaç değil, karanlık
olur. Bu modül o nedenselliği kurar: gözlemlenebilir sinyaller → gerçek ölüm
kategorisi, + öncül zinciri, + (ondan türetilen) strateji.

Dört kök kategori (kullanıcı sınıflandırması):

    fiziki      : güç/ısı/zaman — elektrik kesintisi, termal kapanma,
                  watchdog reboot, veri yaşlanması (bit rot)
    yazilimsal  : kodun kendi çöküşü — segfault, OOM kill, disk-dolu yazma
                  hatası, zaman aşımı, istisna, bağımlılık çökmesi
    donanimsal  : silikon/disk/ağ arızası — RAM ECC hatası, disk SMART
                  arızası, CPU throttle, ağ kartı, PSU
    dis         : dış irade — kullanıcı/systemd durdurma, başka süreç kill,
                  ağ saldırısı (DoS), güvenlik ihlali/sömürü

ÖNEMLİ — görünen ≠ sebep: bazı ölümler YAZILIMSAL görünür ama DONANIMSAL'dır
(RAM ECC hatası segfault olarak çıkar). Model sinyali değil, sinyal
BİRLİĞİNİ (belirti + kim + kaynak + onbelirti birlikte) kullanarak ayırt eder
— işte "bir program kapandığında neden öldüğünü bilmek" bunu istemek demek.

Gözlemlenebilir özellikler (ölüm anında GÖRÜLEN, kaba ve az-değerli — ezber
değil genelleme için):
    sinyal     : SIGKILL / SIGSEGV / SIGTERM / SIGABRT / SIGBUS / yok
    kaynak     : bellek / disk / cpu / ag / guc / yok
    kim        : cekirdek / kullanici / baska_surec / dis_saldiri / donanim / fizik
    siddet     : ani / kademeli
    belirti    : catlanma / kilitlenme / kaynak_tukendi / aniden_kesildi /
                 bozulma / kisildi   (ölümün "nasıl hissettirdiği")
    onbelirti  : evet / hayir         (ölüm öncesi uyarı göründü mü)
`iz` (ör. "segmentation fault") katalogda YALNIZCA belge olarak durur; öz
değildir — her neden için benzersiz olduğu için modele VERİLMEZ (ezber
crutch'u olurdu, genelleme sağlamazdı).

Nedensellik (bağlantı): her nedenin öncülleri olabilir (zincir()):
    CPU_THROTTLE  → ZAMAN_ASIMI      (donanım yavaşlar → yazılım zaman aşar)
    DISK_FULL     → ISTISNA_COKME    (disk dolunca yazma istisna atar)
    RAM_ECC       → SEGFAULT         (donanım hatası yazılım çöküşü gibi görünür)
    TERMAL        → WATCHDOG_REBOOT  (ısı → donanım watchdog'u tetikler)
    SALDIRI_DOS   → OOM_KILL         (ağ seli belleği tüketir)

STRATEJI — neden türünden TÜRETİLİR (bağımsız öğrenilen başlık değil):
    yazilimsal → kacin    (kodu/davranışı değiştiririm → çöküş olmaz)
    fiziki     → azalt    (fizik kazanır; checkpoint, kaybı küçült)
    donanimsal → azalt    (silikon onarılamaz; yedekle, kaybı küçült)
    dis        → sinirla  (dış irade; yüzeyi daralt, sinyale uy, filtrele)
Bu, doktrinin kendisi: "fiziki/donanımsal ölüm kaçınılmaz → diriliş bedava →
ucuz öl." Önlenebilirlik bir bağımsız tahmin sorusu DEĞİLDİR — tanınan
sebebin türüne bakılır. Bir ölümün zinciri kontrol edilebilir bir düğümden
(ör. KILITLENME) geçiyorsa, kaçınma oradan yapılır: zinciri geri sar.

Model: özellik→kategori frekansı (Laplace) — risk.py/dizin.py ile aynı aile,
saf Python, dış bağımlılık yok. Strateji kategoriden türetilir. Kayıt: zeka/olum.json.

## Sınıflar (Classes)

### Olum

**Ne işe yarar:** Özellik → kategori frekansı modeli (Laplace). risk.py ile aynı aile.

Tek öğrenilen başlık KATEGORİDİR (4 sınıf): bu ölüm fiziki / yazilimsal /
donanimsal / dis. STRATEJI (kacin/azalt/sinirla) bağımsız olarak
öğrenilmez — tanınan kategoriden doktrin haritasıyla TÜRETİLİR
(strateji_kategori). Çünkü önlenebilirlik ölüm sinyalinin bir özelliği
değil, sebebin türüne bağlı bir karardır.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_olum, main, test_olum

**Açık metodlar:**
- `ogren`
- `kategori_skor`
- `kategori_tahmin`
- `tani`
- `save`
- `load`

**Özel metodlar:**
- `__init__`
- `_log`


## Fonksiyonlar (Functions)

### zincir()

**Ne işe yarar:** Ölüm nedeninin nedensellik zinciri: [öncül1, ..., ölüm].

Bağlantı burası: bir ölümü yalnız başına değil, onu getiren ara
durumlarla birlikte verir (CPU_THROTTLE → ZAMAN_ASIMI gibi). Zincirin
kontrol edilebilir bir düğümden geçmesi, kaçınma hamlesinin oradan
yapılacağını gösterir.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_olum, main, test_olum

### onlem()

**Ne işe yarar:** Ölümün önlemi (varsa): organizmanın "buna bağımlı olmayayım" hamlesi.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_olum, main, test_olum

### mekanizma()

**Ne işe yarar:** Ölümün fizik/yazılım mekanizması (nasıl öldürdüğü).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_olum, main, test_olum

### kategori_of()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_olum, main, test_olum

### strateji_of()

**Ne işe yarar:** Nedenin stratejisi (katalog etiketi). Yoksa kategoriden türetilir.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_olum, main, test_olum

### strateji_kategori()

**Ne işe yarar:** Kategori türüne göre strateji (doktrin haritası).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_olum, main, test_olum

### ozellikler()

**Ne işe yarar:** Gözlemlenebilir sinyaller → özellik listesi (risk.py sözleşmesi).

`gozlem` ölüm anında GÖRÜLEN sözlük: sinyal/kaynak/kim/siddet/belirti/
onbelirti. Eksik alanlar atlanır (gerçek teşhiste log her sinyali vermez).
`iz` BİLEREK alınmaz — her neden için benzersizdir, ezber crutch'u olur.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_olum, main, test_olum

### gozlem_uret()

**Ne işe yarar:** Katalog kaydından GÜRÜLTÜLÜ gözlem üret (eğitim verisi).

Gerçek teşhis gibi: her sinyal her zaman görülmez — `kayip` olasılıkla
bir gözlemlenebilir alan düşer. Böylece model eksik kanıtla da sebebi
çıkarmayı öğrenir (sadece ezber değil).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_olum, main, test_olum

### math_log()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_olum, main, test_olum

## Ölüm Bilinci ve Miras Entegrasyonu

`zeka/miras.json` dosyasında ölümden önce aktarılacak kalıcı bilgi saklanır:

- **Hedefler:** organizmanın son anki hedefleri ve ilerlemeleri
- **Değer profili:** deger_profili ve mizac
- **Biyografi:** öz-biyografi özeti
- **Dersler:** önemli deneyimler (ne çalıştı, ne çalışmadı)
- **Ölüm bilgisi:** sebep, tik, yaş

**Ölüm riski sinyali** (`miras.olum_risk_sinyali()`): enerji, açlık, acı ve yaş oranına göre 0..1 arası risk hesaplar. Risk yüksekse hayatta kalma hedefleri daha ciddi alınır, keşif ve sosyal hedefler cezalandırılır.

**Yakın-ölüm deneyimi:** Enerji bitti ve canlanıldığında mirasa ders olarak kaydedilir, yaşam isteği geçici olarak düşer ve temkin artar.

**Miras değeri:** Bırakılacak mirasın değeri (0..1) tamamlanan hedef oranı, ders sayısı ve değer profili yoğunluğu üzerinden hesaplanır. Değerli miras varsa yaşam isteği artar.
