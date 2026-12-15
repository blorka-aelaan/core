# olcum_sezgi.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/olcum_sezgi.py`
- **Açıklama:** Sezgi gerçekten ödülü öngörüyor mu?  (journal.jsonl'daki ust_ogren satırları üzerinde)

Yöntem (prequential = geleceğe bakmaz):
  her satır t için, hafıza yalnızca t-bosluk'a kadar olan satırları bilirken
  kavram_sezgi(sahne_t)[komut_t] sorulur; SONRA satır t hafızaya yazılır.

Ölçü: AUC = rastgele seçilen bir ÖDÜLLÜ satırın sezgisinin, rastgele seçilen bir NÖTR satırın
sezgisinden yüksek olma olasılığı.  0.5 = şans.  Üç yöntem aynı satırlarda kıyaslanır:
  sahne  : gerçek kod (z-skor + Δ sahnesi, birleştirmeli prototip hafızası)
  ham    : eski gösterim (ham S_t kosinüsü, k-en-yakın)  -> ortak taban yüzünden zayıf olmalı
  komut  : sahneden bağımsız, komutun şimdiye kadarki ortalama ödülü (eski 'komut başına centroid')
Permütasyon: ödüller satırlar arasında karıştırılıp aynı işlem tekrarlanır -> p-değeri.

Çalıştır:   python olcum_sezgi.py                (journal.jsonl)
            python olcum_sezgi.py --sentetik     (boru hattı kendi kendini sınar)

## Sınıflar (Classes)

### Bellek

**Ne işe yarar:** __init__'i atlayan hafif sarmalayıcı: yalnızca kavram_* yöntemleri kullanılır.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: olcum_ablasyon

**Özel metodlar:**
- `__init__`


### HamKNN

**Ne işe yarar:** Eski gösterim: ham S_t kosinüsü, birleştirmesiz, aynı k / eşik / ağırlık kuralı.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: olcum_ablasyon

**Açık metodlar:**
- `sorgu`
- `ekle`

**Özel metodlar:**
- `__init__`


## Fonksiyonlar (Functions)

### auc()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: olcum_ablasyon

### tabakali_auc()

**Ne işe yarar:** KOMUT İÇİ AUC: yalnızca aynı komutun ödüllü/nötr satırları karşılaştırılır; komutlar
çift sayısıyla ağırlıklanır. Komut kimliği (ve ona bağlı taban) etkisizleşir.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: olcum_ablasyon

### tabakali_rapor()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: olcum_ablasyon

### bootstrap_fark()

**Ne işe yarar:** Satırları yeniden örnekleyip tabakalı AUC farkı (sahne−komut, sahne−ham) için %95 aralık.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: olcum_ablasyon

### sahneleri_hazirla()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: olcum_ablasyon

### gecis()

**Ne işe yarar:** Prequential tek geçiş. Döner: satır başına (sahne, ham, komut) sezgi değerleri (None=bilinmiyor).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: olcum_ablasyon

### rapor()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: olcum_ablasyon

### sentetik()

**Ne işe yarar:** mod='sahne': ödül SAHNEYE bağlı (durum=1 iken komut 3 ödüllü).
mod='komut': ödül yalnızca KOMUTA bağlı (komut 3 hep %50 ödüllü, sahneden bağımsız).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: olcum_ablasyon

### main()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: olcum_ablasyon
