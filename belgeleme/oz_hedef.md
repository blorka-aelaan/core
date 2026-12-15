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

**Özel metodlar:**
- `__init__`
- `_hesapla_baglam`
- `_hesapla_keşif_skoru`
- `_yeni_hedef_uret`


## Fonksiyonlar (Functions)

### zaman_tiki()

**Ne işe yarar:** Gerçek saate bağlı, yeniden başlatmada sıfırlanmayan tik (30 sn'lik birim).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, organism, test_hedef_kopru, test_oz_hedef_kalici, test_oz_hedef_olcum
