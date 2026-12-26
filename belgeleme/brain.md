# brain.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/brain.py`
- **Açıklama:** CORE brain — öğrenen beyin.

Hebbian/koşullanma tarzı basit bir öğrenme: her (uyaran, eylem) çiftinin
bağlantısı, eylemin enerjiye yansıyan sonucuna göre güçlenir ya da zayıflar.
"Şeker kokusu + bu hareket = doydum" → bağlantı sertleşir.

Öğrenme kuralı: hata-güdümlü delta (damak/guvenlik ile aynı aile) +
Faz 1 genişlemeleri:
  · S2 bağlam çaprazları: _bilesen() kolon-jetonu çiftlerini ("×" ile)
    ekler — etkileşim koda yazılmadan öğrenilir. Kaydedilen günlük
    stim'ine EKLENMEZ (eski kayıtlarla uyumlu); pay 75/25 bütçeyle
    dağıtılır ki tekil jetonların öğrenme hızı düşmesin.
  · S4 ince girdi: L/M/H-A/O/T kovalarına ek olarak onluk e:/h: kovaları.
  · S5 hijyen: dokunulan bağlantı sönümlenir ve ±AGIRLIK_TAVAN'a kırpılır
    (ör. 12.7'ye şişen eat ağırlığı); hatıra son pencere + |R|>=3 şok
    olaylarını yeniden oynatır.
  · (S1 geriye-akış izi DENENDİ ve ablasyonla ELENDİ — aynı veri
    görüntüsünde iki hedefte de kayıp: anlık R'de A r 0.900→0.698,
    getiri-to-go'da 0.435→0.376; karıştırma kontrolü üstünlüğü
    P(C≥A)=0.048→0.286'ya düştü. Geriye akış bu veride yalnız gürültü
    ekledi; ertelenmiş krediyi gıdadaki credit() taşımaya devam eder.)
Beyin bedenin bir parçasıdır: 10 tikte bir ve kapanışta atomik olarak
brain.json'a yazılır (tmp + rename); doğuşta oradan yüklenir.

## Yaşam İsteği ve Duygu Etkisi

`update_dynamic_params()` içinde `drives.mood_etki()` çağrısıyla yaşam isteği ve duygular lr/epsilon üzerinde etkilidir:

- Yaşam isteği düşük (<0.3): lr %20, epsilon %15 düşer (daha temkinli)
- Yaşam isteği yüksek (>0.7): epsilon %10 artar (daha çok keşfet)
- Korku > 0.6: lr %25, epsilon %20 düşer
- Mutluluk > 0.7: lr %15, epsilon %15 düşer
- Merak > 0.6: epsilon %20 artar
- Güven < 0.3: epsilon %15 artar

## Sınıflar (Classes)

### Brain

**Ne işe yarar:** Özellik-bazlı Hebbian beyin.

Uyaran '|' ile parçalanır; her (özellik, eylem) bağlantısı ayrı
öğrenir, eylem skoru = özelliklerin TOPLAMI. Böylece "açlık=A → eat"
bir kez öğrenilir, her konumda geçerlidir (genelleme). Durum-tek-
ağırlık tablosu yerine ~165 bağlantı yeter — hepsi sık görülür.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: _test_saglik, arabeyn, egit_ag, kanit_ogrenme, main, organism, test_aliskanlik, test_beyin_kalici, test_capraz_kanit, test_deterministik_replay, test_kesif, test_kullan, test_learning_quality, test_merak, test_stres, test_ust_beyn, test_uyku_egit

**Açık metodlar:**
- `update_dynamic_params`
- `episodic_push`
- `episodic_recall`
- `record_usage`
- `familiarity_boost`
- `ogren_saglik`
- `uretsaglik_sinyeli`
- `working_remember`
- `working_sindir`
- `calisma_bellekten_konsolide`
- `stimulus`
- `features`
- `decide`
- `score`
- `guven`
- `learn`
- `credit`
- `hatira`
- `konsolide`
- `grupla_ve_ozet`
- `report`
- `save`
- `load`
- `bagirlik_dagilimi`

**Özel metodlar:**
- `__init__`
- `_kanitli_mi`
- `_capraz_kullanim_temizle`
- `_usage_dondur`
- `_usage_tavanla`
- `_baglam_kullanim`
- `_az_deneyimliyi_sec`
- `_saglik_key`
- `_bilesen`
- `_capraz_mi`
- `_get`
- `_yaz`
- `_budama_adayi`
- `_stim_kalip`

