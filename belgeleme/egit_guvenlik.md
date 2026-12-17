# egit_guvenlik.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/egit_guvenlik.py`
- **Açıklama:** Güvenlik beyini eğitim hattı — DENEY-SİMÜLASYONU (kural yazılmaz).

Buradaki ZARAR KODLARI gerçekten çalıştırılır: rastgele durumlardan
mini ömürler simüle edilir; etiket "şimdi uygulasaydı yaşar mıydı?"
SORUSUNUN SONUÇTAN gelir. Hiçbir eşik/kural sayılmaz — sadece dünya
fiziği (metabolizma) ve zarar kodları.

  python3 egit_guvenlik.py                  # sentetik senaryolarla eğit
  python3 egit_guvenlik.py --deneyim        # YAŞARKEN verilen kararları
                                            # (guvenlik_veri.jsonl) sonuç
                                            # etiketleyip eğitim verisine kat

Sentetik eğitim, bedenin `energy_cap` değerinin tamamını ve kapının kabul
ettiği 0–200 şok aralığını kapsar. Yaşam simülasyonundaki yemek kararı da
bedenin enerji/açlık eşikleriyle eşleşir. `--deneyim` yalnızca güncel
`SURUM` damgalı kayıtları kullanır; eski yemek/enerji özellikleri yeni
modeli yanlılaştırmaz.

İleride: cpu/ram/disk kaynak düşüşleri bu dosyaya yeni zarar kodı olarak
eklenir; özellik uzayı guvenlik.features(..., ek={...}) ile genişler.

## Fonksiyonlar (Functions)

### zarar_uygula()

**Ne işe yarar:** Zarar kodunun etkisi. durum: süreli zarar kuyruğu.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### fizik()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### mini_omur()

**Ne işe yarar:** Şoku UYGULA ve 'tik' boyunca yaşat. True = yaşadı.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### senaryo_uret()

**Ne işe yarar:** (feats, etiket): etiket = simülasyon SONUCU (kural yok).

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### deneyim_yukle()

**Ne işe yarar:** Yaşarken verilen kararlar → simülasyonla etiketlenir → veriye
dönüşür.

Hata muhasebesi önemli:
  * aşırı cesaret = "uygula" dedi ama sim ölüm diyor  → HATA
  * erteleme    = "bekle" dedi, sim "yaşardı" diyor      → HATA DEĞİL
    (bilinçli erteleme; sadece fırsat kaçırması sayılır)
Süremsiz (damgasız) kayıtlar ayrı tutulur.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### _marj_kova()

**Ne işe yarar:** Bir özellik listesinden marj kova anahtarını çıkar (şemadan bağımsız).

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### rapor()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### main()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
