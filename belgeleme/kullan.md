# kullan.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/kullan.py`
- **Açıklama:** Kullan — komut kullanımı öğretmeni (nesnel doğrulayıcı, LLM'siz).

Organizmanın HANGİ komutu NE ZAMAN kullanacağını öğrendiği modül.
Öğretmen dışarıdan verilmiş bir kural tablosu değildir: dosya sistemi
ve dpkg'nin kendisidir. Bir hedef kurulur ("şu dosyayı bul", "şu dosya
hangi pakette", "şu dizinde ne var", "şu dosya kaç satır", "şu dizge
dosyada var mı"). Organizma beyaz listeden bir komut seçer (cmd:find,
cmd:ls, cmd:grep ...). Komutun çıktısı hedefi gerçekten karşılıyorsa
+6 enerji ödülü verilir; karşılamıyorsa ödül yok (maliyet zaten
harcanmıştır).

Beyin özellik-bazlı olarak şöyle öğrenir:
    (gorev:DOSYA_BUL, cmd:find) → +6

"Ne zaman" sorusu kendiliğinden ortaya çıkar: açken eat uygun olduğu
için organizma yemeğe gider, tokkken iş eylemlerine yönelir.

Güvenlik:
  * yalnızca salt-okunur komutlar (which, file, find, ls, wc, grep,
    head, tail, stat, du, dpkg, apt-cache, ps, pgrep, systemctl, ip, df)
  * nmap/ping yalnızca AG_TARA hedeflerinde, argv modülde kurulur;
    kapsam kilidi ag_kapsam.json'dur — VARSAYILAN RED (Faz 0)
  * BENI_TARA (Katman 1+2): kendini tarama — 127.0.0.1'de port/servis
    keşfi (nmap -sV), ss ve curl kapıları; zemin gerçeği /proc socket
    tablosu (komutlardan bağımsız, judge-time); ayrı bayrak:
    ben_tarama — VARSAYILAN RED
  * argümanlar liste olarak geçirilir (shell yok)
  * desenler dosya içeriğinden, yollar dosya sisteminden gelir;
    kullanıcı girdisi asla doğrudan komuta sızmaz
  * find/grep yalnızca güvenli köklerle sınırlıdır
  * DOSYA_BUL, alt klasördeki hedefleri de gerçek yollarıyla doğrular;
    komut araması güvenli kök içinde kalır ve yalnızca kök düzeyindeki
    hedeflerde yalın dosya adı kanıt sayılır
  * cwd = /tmp: göreli ad argümanları yanlışlıkla hedefi bulamaz

## Sınıflar (Classes)

### Kullan

**Ne işe yarar:** Komut kullanımı öğretmeni: hedef kurar, çıktıyı yargılar.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, organism, test_ag, test_kullan

**Açık metodlar:**
- `birak`
- `don`
- `eylemler`
- `uygula`
- `rapor`

**Özel metodlar:**
- `__init__`
- `_hedef_kur`
- `_dosya_listesi`
- `_h_dosya_bul`
- `_h_paket_sor`
- `_h_dizin_liste`
- `_h_dosya_oku`
- `_h_metin_ara`
- `_sistem_komutlarini_tara`
- `_canli_adlar`
- `_h_surec_sor`
- `_h_surec_say`
- `_h_dosya_say`
- `_doc_dizini`
- `_h_dosya_olc`
- `_h_sistem_sor`
- `_h_dosya_ozet`
- `_h_dosya_ham`
- `_h_konfig_oku`
- `_h_log_oku`
- `_h_porta_dinle`
- `_paket_listesi`
- `_h_paket_versiyon`
- `_servis_listesi`
- `_servis_durumu`
- `_h_servis_sor`
- `_disk_listesi`
- `_h_disk_sor`
- `_arayuz_listesi`
- `_h_ag_sor`
- `_kapsam_damgasi`
- `_kapsam_yukle`
- `_nmap_ogrenme_yukle`
- `_nmap_ogrenme_kaydet`
- `_nmap_ogrenme_guncelle`
- `_ag_kapali`
- `_ag_ip_izinli`
- `_ag_adaylar`
- `_ag_komsu_satiri`
- `_ag_gercek`
- `_ben_tarama_acik`
- `_ben_dinleme`
- `_ben_http_port`
- `_ss_dinleme`
- `_h_ag_tara`
- `_h_beni_tara`
- `_maskeli_mi`
- `_zarar_tipi`
- `_enerji_etkisi`
- `_olum_olasiligi`
- `_harita`
- `_argv_kur`
- `_dogrula`
- `_kos`


## Fonksiyonlar (Functions)

### ozet()

**Ne işe yarar:** Çıktının ilk anlamlı satırı (gözlem kısaltması).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, organism, test_ag, test_kullan

### _surec_say()

**Ne işe yarar:** Bağımsız öğretmen: /proc'ta comm == ad kaç süreç? (ps DEĞİL.)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, organism, test_ag, test_kullan

### _dizin_say()

**Ne işe yarar:** Bağımsız öğretmen: dosya sayısı — find -P ile AYNI tanımla.

Sembolik bağlantılar sayılmaz ve takip edilmez (find `-type f` gibi);
aksi halde find çıktısıyla doğrulayıcı asla eşleşmez.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, organism, test_ag, test_kullan
