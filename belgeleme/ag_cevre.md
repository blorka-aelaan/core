# ag_cevre.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/ag_cevre.py`
- **Açıklama:** ag_cevre.py — Ağ çevresi izleyici: MAC kaydı, anomali tespiti, olay güdümlü tarama.

Tasarım (Emrah'ın tarifi):
  1. `arp-scan` ile çevre sakin ve ucuz biçimde yoklanır; cihazlar MAC adresiyle
     kaydedilir ve sınıflandırılır (pc, mobile, tv, yazici, ag_cihazi, iot ...).
  2. Yeni (hiç görülmemiş) her cihaz, farklı araç/aşamalarla (nmap hızlı, tam TCP,
     güvenli NSE betikleri, ad çözümleme) BİR KEZ kapsamlı taranır ve sonuç kaydedilir.
  3. Bilinen cihazlar tekrar tekrar taranmaz. Yalnızca olay olursa yeniden bakılır:
       - yeni/değişmiş MAC-IP eşleşmesi, ağ geçidi MAC'i değişimi, ARP çakışması,
       - uzun süre kayıp olup dönen cihaz,
       - bilinen bir cihazdan kendisine gelen anormal istek (tarama benzeri trafik),
       - tanınmayan bir IP'den bağlantı.
     Ciddi olaylar KOMPLE (tam) tarama başlatır: agresif ARP süpürmesi + tüm çevrimiçi
     cihazlara derin tarama.
  4. Yapılacak iş yokken hiçbir şey yapmaz (`due_in` > 0): sürekli tekrar yok.

Güvenlik:
  * Kapsam kilidi: hedefler her zaman `kapsam_fn()` (ag_kapsam.json) ağlarının içinde
    olmak zorundadır; kapsam dışı IP için hiçbir komut üretilmez.
  * Komutlar sabit listeden ve argv olarak kurulur (shell yok).
  * Ağdan gelen metinler (banner, hostname, vendor) veridir; kısaltılır, kontrol
    karakterleri temizlenir ve hiçbir yerde komut/talimat olarak yorumlanmaz.
  * Cihaz türü birden fazla ipucuyla sezgisel belirlenir; güven skoru kesin olasılık değildir.
  * "Tanıdık" etiketi aynı kayıtlı ağ kimliğinin en az üç ayrı günde ve yedi güne yayılarak
    görülmesini ister. Bu etiket güvenlik veya erişim onayı vermez.
  * Kayıttaki `guven: bilinen`, ilk derin taramanın tamamlandığını anlatır; cihazın güvenli
    ya da yetkili olduğunu göstermez.

## Sınıflar (Classes)

### CevreIzleyici

**Ne işe yarar:** MAC anahtarlı cihaz kaydı + olay güdümlü tarama zamanlayıcısı.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: ag_beyin, decision, organism, test_ag_cevre, test_ag_cevre_entegre

**Açık metodlar:**
- `kaydet`
- `ayar`
- `due_in`
- `adim`
- `dis_olay`
- `baglanti_gozlemi`
- `ozet`

**Özel metodlar:**
- `__init__`
- `_bos`
- `_yukle`
- `_kapsamda`
- `_is_calisiyor`
- `_is_icin_bekleme`
- `_sessiz`
- `_hata`
- `_cevrimici_sayi`
- `_olay`
- `_yurut`
- `_arka_planda_baslat`
- `_arp_argv`
- `_varsayilan_gecit`
- `_supurme`
- `_birlestir`
- `_yetim_isler`
- `_sinir_uygula`
- `_sinifla`
- `_kuyruga_ekle`
- `_kuyruk_temizle`
- `_asamalar`
- `_siradaki_is`
- `_is_baslat`
- `_asama_argv`
- `_is_isle`
- `_asama_kaydet`
- `_is_bitir`
- `_asama_uygula`
- `_tam_tarama`


## Fonksiyonlar (Functions)

### temiz_metin()

**Ne işe yarar:** Ağdan gelen metni güvenli veriye çevirir (kısalt, kontrol karakteri sil).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: ag_beyin, decision, organism, test_ag_cevre, test_ag_cevre_entegre

### olay_alanlari()

**Ne işe yarar:** Olayı journal.log(**alanlar) için güvenli hale getirir (journal'ın `t` alanı çakışmasın).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: ag_beyin, decision, organism, test_ag_cevre, test_ag_cevre_entegre

### mac_normalize()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: ag_beyin, decision, organism, test_ag_cevre, test_ag_cevre_entegre

### rastgele_mac_mi()

**Ne işe yarar:** Yerel yönetimli (locally administered) bit: telefonların özel/rastgele MAC'i.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: ag_beyin, decision, organism, test_ag_cevre, test_ag_cevre_entegre

### arp_ayristir()

**Ne işe yarar:** `arp-scan --plain` çıktısını ayrıştırır: IP, MAC, üretici, DUP sayısı.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: ag_beyin, decision, organism, test_ag_cevre, test_ag_cevre_entegre

### nmap_xml_ayristir()

**Ne işe yarar:** nmap XML → {ip: {portlar, os, mac, uretici, betikler}}. Hatalıysa ValueError.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: ag_beyin, decision, organism, test_ag_cevre, test_ag_cevre_entegre

### siniflandir()

**Ne işe yarar:** Sezgisel sınıf: (sinif, guven 0..1, ipuclari). Kesinlik iddia etmez.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: ag_beyin, decision, organism, test_ag_cevre, test_ag_cevre_entegre
