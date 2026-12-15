# gorev.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/gorev.py`
- **Açıklama:** Tezgâh — görev organı: Debian klasör envanteri.

Organizmaya iş verilir: kaynak köklerinin (varsayılan /usr/share/doc,
/etc) altındaki klasörleri tek tek inceler ve her klasör için bir
envanter satırı yazar: ad + dosya sayısı + karakter.

Okuma VE yazma zorunludur — ham sayım (tek `find`) iş sayılmaz; her
kalem iki alt süreç demektir, yani gerçek CPU harcar. Süre dolarsa ve
hedefe ulaşılmadıysa görev cezası (enerji şoku) doğar; şok mevcut
güvenlik kuyruğuna girer, uygulanıp uygulanmayacağına güvenlik beyni
karar verir. Böylece "iş yapmazsan ceza alırsın" kuralı ikinci bir
irade gerektirmez — mevcut öğrenilmiş model uygular.

## Sınıflar (Classes)

### Hedef

**Ne işe yarar:** Bir uzun vadeli hedef: aciklama + oncelik + adim listesi.

oncelik buyuk olan hedef yigindan once cikar (HedefYigin).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, test_tezhah

**Özel metodlar:**
- `__init__`


### HedefYigin

**Ne işe yarar:** Oncelikli hedef yigı: en yuksek oncelikli hedef en tepedir.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, test_tezhah

**Açık metodlar:**
- `push`
- `pop`
- `peek`
- `bos`

**Özel metodlar:**
- `__init__`
- `__len__`


### UzunVadePlan

**Ne işe yarar:** Bir hedefin adim adim gerceklestirilecegi uzun vadeli plani.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, test_tezhah

**Açık metodlar:**
- `bir_adim`
- `bitti`

**Özel metodlar:**
- `__init__`


### Option

**Ne işe yarar:** Bir seçenek (geçici alt-politika): birden fazla tik boyunca aktif olur.

Örnekler:
- "yemek": hungry > threshold'a kadar wander, sonra eat
- "kapali_ag": kapat_ag komutunun başarılı olana kadar tekrar dene
- "dizin_tarasa": belirli derinlikte klasör tara

Attributes:
    ad: seçeneğin adı
    max_tik: maksimum tik sayısı bu seçenek aktif kalabilir
    adim_fonksiyonu: her tikte ne yapacağını belirleyen fonksiyon
    tamamlandi: seçenek başarıyla tamamlandı mı
    tik: seçeneğin başladığı tik

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, test_tezhah

**Açık metodlar:**
- `baslat`
- `guncelle`
- `bitti`

**Özel metodlar:**
- `__init__`


### Tezgah

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, test_tezhah

**Açık metodlar:**
- `hedef_ekle`
- `plan_baslat`
- `plan_adimi_yurut`
- `plan_rapor`
- `reload_dizin`
- `konum_aktif`
- `nedir_bir`
- `konum_bir`
- `aktif`
- `hedef`
- `ilerleme`
- `hedef_ulasildi`
- `bitti_mi`
- `sure_kontrol`
- `calistir_bir`

**Özel metodlar:**
- `__init__`
- `_katalog_sayisi`
- `_katalog_adlari`
- `_goc_yap`
- `_supheli_temizle`
- `_jsonl_aktar`
- `_katalogdan_oku`
- `_haric_mi`
- `_duvar_listesi`
- `_erisilemezleri_isle`
- `_klasorleri_tara`
- `_dosya_kayitlari`

