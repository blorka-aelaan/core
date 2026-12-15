# kanit_ogrenme.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/kanit_ogrenme.py`
- **Açıklama:** Öğrenme kanıtı — kanit_ogrenme.py

"Öğrendiğini nasıl kanıtlayabiliriz?" — salt-okunur, karşıt-olgusal
kontrollü deneysel yanıt. journal.jsonl ve zeka/brain.json asla
yazılmaz; canlı organizma döngüsü etkilenmez.

YÖNTEM (gözden geçirmesiyle düzeltildi):
  · Zamansal bölüme: jurnal ilk %85 EĞİTİM / son ~%15 TEST; replây
    beyinleri yalnızca eğitimden kurulur, test penceresini hiç görmez.
  · ust1() düzeltildi: her (uyaran, eylem) grubu KENDİ uyaranıyla
    puanlanır (eski sürümde döngü değişkeni dışarıda kalıyordu → tüm
    gruplar tek uyaranla puanlanıyordu), R'ler ORTALAMASIYLA ve
    beraberlik sabit-tohumlu paylaşılan sırayla kırılır (tüm beyinler
    aynı grup sırasını görür).
  · plasebo: R'ler karıştırılmış replây × N (varsayılan 50); p
    değerleri gerçek plasebo dağılımından hesaplanır.
  · Sıfır beyin sabit skor fonksiyonudur: korelasyonu TANIMSIZDIR —
    "r=0.000" kontrol sonucu sayılmaz, varyans ayrıca raporlanır.

DENEYLER:
  1) RETANSİYON/GENELLEME — test skor↔R: canlı (test'i gördü =
     retansiyon üst sınırı) vs replây-85 (görmedi = genelleme) vs
     plasebo vs sıfır.
  2) DOZ-TEPKİ — %0…%100 ince dozlar, sabit test penceresi.
  3) MEKANİZMA — ara:var→cmd:wc koşullu ağırlık replây-85'te + plasebo
     üstünlüğü + testteki gerçek R ile dünya uyumu.
  4) DAVRANIŞ — çevrimdışı politika: argmax üst-1 isabeti, politika
     değeri (seçilen eylemin ort. R'si), plasebo karşılaştırması.
  5) YENİ HEDEF — bilinmeyen token / görev kimliği ile sonda sınav
     (dürüst sınırla: yeni hedefin kendi doğru eylemi bilinemez).

Not: replây yalnızca jurnalleşen learn kayıtlarını (her 10. tik)
oynatır; canlı beyin ayrıca ders/gecikmeli kredi aldı → replây bir
alt sınırdır.
Veri kaynağı: en son jurnal arşivi (arsiv/journal_*.jsonl) + canlı
journal.jsonl — jurnal 20MB'da otomatik arşivlendiği için tarihsel
learn kayıtları arşivde kalır (tek başına canlı dosya yetersiz güç verir).
Kullanım: python3 kanit_ogrenme.py [--perm 2000] [--plasebo 50]

## Fonksiyonlar (Functions)

### jurnal_dosyalari()

**Ne işe yarar:** Canlı jurnal + en son jurnal arşivi (kronolojik sırada).

Jurnal 20MB'da main.py tarafından otomatik arşivlenir; tek başına
canlı dosya arşivlenmiş learn kayıtlarını görmez. Epoch'un son
parçası = en yeni arşiv + canlı dosya.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### learn_kayitlari()

**Ne işe yarar:** Verilen jurnal dosyalarından learn satırlarını kronolojik okur
(salt okuma; dosya sırası = kronoloji).

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### pearson()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### r_ve_perm()

**Ne işe yarar:** skor↔R korelasyonu + permütasyon null'dan p değeri.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### sabit_skor()

**Ne işe yarar:** Beyin tüm çiftlerde aynı skoru veriyorsa True (sabit fonksiyon).

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### replay()

**Ne işe yarar:** Learn kayıtlarını sırayla beyne oynat (hatıra ile aynı kural).

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### grupla()

**Ne işe yarar:** uyaran → {eylem: [R...]} — ortalama R ile adil karşılaştırma.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### ust1()

**Ne işe yarar:** Argmax gerçekten en yüksek ortalama R'li eylemi seçiyor mu?

Döner: (doğru, toplam, şans, politika_değeri). politika_değeri =
seçilen eylemlerin ortalama R'si. Beraberlik, sabit tohumlu
paylaşılan sırayla kırılır: her beyin aynı grup sırasını ve aynı
karışımı görür (adil karşılaştırma).

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### agirlik_tablosu()

**Ne işe yarar:** (etiket, cmd:wc) bağlantı ağırlıkları — kuralın mekanizması.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### main()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
