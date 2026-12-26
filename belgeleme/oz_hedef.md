# oz_hedef.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/oz_hedef.py`
- **Açıklama:** oz_hedef.py — Özgür Hedef Üretimi & Keşir Motoru.

Organizmaya "içsel merak" — yani dışarıdaki ödülden bağımsız,
sürenlilik, keşif ve novelty tabanlı hedefleme yeteneği verir.

Altyapı:
  1. Mevcut drive/energy durumundan "surprise/novelty" skoru çıkar
  2. Mevcut hedeflere (gorev.json/tezgah) ekstra "keşir hedefi" ekle
  3. Bu hedefi main.py metabolism/energy döngüsüne modüle entegrasyonu

ASM beceri hedeflerinde, ASM durum raporu mevcutsa yeni primitive ve görev
sayısına ek olarak son pencerede en az 5 bilgilendirici görev kanıtı aranır.
Bu ölçümler hedef ilerlemesini doğrular; komut veya beden yetkisi vermez.

## Sınıflar (Classes)

### HedefSeviyesi

**Ne işe yarar:** Hedef öncelik seviyeleri. Düşük değer = daha yüksek öncelik.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, organism, test_hedef_kopru, test_oz_hedef_kalici, test_oz_hedef_olcum


### KaliciHedefDeposu

**Ne işe yarar:** Gerekçeli, kalıcı (JSON) hedef deposu. Bkz. yukarıdaki açıklama.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, organism, test_hedef_kopru, test_oz_hedef_kalici, test_oz_hedef_olcum

**Açık metodlar:**
- `yukle`
- `eski_tikleri_gec`
- `kaydet`
- `ekle`
- `degistir`
- `degerlendir`
- `yansima`
- `rapor_yaz`
- `ozet`

**Özel metodlar:**
- `__init__`
- `_gecerli_seviye`
- `_gerekce_kontrol`
- `_tohumlari_ekle`


### OzHedef

**Ne işe yarar:** Özgür hedef motoru.

MLP beyninin activation'ını ve reward trendini kullanarak,
organizma "ne öğrenmemişim, keşfettiğimi" sorusuna cevap verir.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, organism, test_hedef_kopru, test_oz_hedef_kalici, test_oz_hedef_olcum

**Açık metodlar:**
- `guncelle`
- `mevcut_hedef`
- `hedef_secildi`
- `kalici_yol`
- `kalici_yol_ayarla`
- `zaman_tiki`
- `kaydet`
- `olcum_ayarla`
- `olc`
- `hedef_ekle`
- `hedef_degistir`
- `hedef_degerlendir`
- `kopru_ayar`
- `kopru_olustur`
- `kalici_hedefler`
- `yansima`
- `durum`
- `deger_etkisi`
- `miras_guncelle`
- `hedef_sistemi_sorgula`

**Özel metodlar:**
- `__init__`
- `_hesapla_baglam`
- `_hesapla_keşif_skoru`
- `_yeni_hedef_uret`
- `_deger_yolu`
- `_deger_yukle`
- `_deger_kaydet`

## Yeni Özgür Hedefler (2026-12-22)

### KOMUT_OGRENME_BASLIGI ("Tüm Sistem Komutlarını Öğren")
Komut kataloğundaki her komutu sırasıyla `--help` ile öğrenir. `komut_ogrenme` organı üzerinden ilerleme takip edilir. Seviye: UZUN.

### SISTEM_KONTROLU_BASLIGI ("Sistemi Kontrol Et ve Yönet")
Öğrenilen komutları çalıştırarak bilgisayarı kendi vücudu gibi yönetir. Komut öğrenme %50'ü geçtiğinde ve yaşam isteği > 0.5 olduğunda aktif olur. Seviye: UZUN.

## Değer Sistemi (Değer Profili ve Mizac)

`zeka/degerler.json` dosyasında saklanır:

**deger_profili:**
- `hayatta_kalma` (1.0): Hayatta kalmanın önemi
- `kanit` (0.9): Kanıt/doğruluk önemi
- `kesif` (0.35): Keşif önemi
- `otonomi` (0.6): Otonomi önemi

**mizac:**
- `temkin` (0.35): Temkinli davranış
- `merak` (0.35): Merak duygusu
- `sebat` (0.5): Sebat/kararlılık

Değerler deneyimle şekillenir: `oz_biyografi.py`'deki `deger_ayarlari()` metodu journal'i tarayarak delta önerileri üretir ve `lr=0.01` ile uygulanır.

## Ölüm Bilinci

`olum_risk_sinyali()` fonksiyonu (miras.py) enerji, açlık, acı ve yaş oranına göre 0..1 arası ölüm riski hesaplar. Risk yüksekse:
- Hayatta kalma hedefleri daha ciddi alınır
- Keşif ve sosyal hedefler cezalandırılır
- Yaşam isteği azalır

## Fonksiyonlar (Functions)

### zaman_tiki()

**Ne işe yarar:** Gerçek saate bağlı, yeniden başlatmada sıfırlanmayan tik (30 sn'lik birim).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, organism, test_hedef_kopru, test_oz_hedef_kalici, test_oz_hedef_olcum
