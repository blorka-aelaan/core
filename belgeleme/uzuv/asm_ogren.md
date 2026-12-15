# asm_ogren.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/uzuv/asm_ogren.py`
- **Açıklama:** asm_ogren.py — x86-64 Assembly öğrenme organı (profesyonel sürüm)

CORE organizmasının ``uzuv`` (Assembly) organı için otomatik program-öğrenme
döngüsü. Sadece Python standard kitaplığı (stdlib) kullanılır.

Mimari
------
- ``Emulator``:      Bellek/rakım/yığın desteği olan hızlı x86-64 emülatörü.
- ``TaskGenerator``: Müfredat (curriculum) tabanlı görev üretir; emülatörle
                     üretir, ``AsmUzuv`` ile gerçek makinede doğrular.
- ``BeamSearchSolver``: Aile ağırlıklarıyla kışmalı arama (beam search) ile
                        çözüm üretir.
- ``WeightTable``:   Bağlamsal op-aile ağırlıkları (isabet / deneme).
- ``LearningState``: Öğrenme durumu (seviye, geçmiş, ağırlıklar) diske
                     kalıcılaşır (atomik yazma).
- ``AssemblyLearner``: Zaman sınırlı öğrenme döngüsünü koordine eder.
- CLI:               ``--dakika``, ``--kiyas``, ``--rapor``, ``--seed``,
                     ``--kok`` seçenekleri.

Kullanım (``uzuv/`` dizininde)::

    python3 asm_ogren.py --dakika 5      # öğren
    python3 asm_ogren.py --kiyas 40      # öğrenilmiş ağırlık vs düz arama
    python3 asm_ogren.py --rapor         # rapor yazdır
    python3 asm_ogren.py --coz-json gorev.json  # örneklerden program ara

`--coz-json` girdisindeki `bellek_girdi` ve `bellek` alanları bellek
eşlemeleri olmalıdır. Adresler tam sayı veya JSON'daki ondalık metin anahtarı,
değerler ise `0..255` aralığında tam sayı baytlardır; sınır dışı, yinelenen
veya yalnızca dönüştürülebilen değerler reddedilir.

Öğrenme durumu yüklenirken geçmiş kayıtları da doğrulanır. Bozuk kayıtlar
uyarıyla atlanır; eski fakat temel alanları geçerli kayıtlar, çözüm uzunluğu
bilinmiyorsa da korunur.

Canlı organizma akışında ana beyin ASM uzvuna `UzuvKomutu` gönderir; uzuv
oturum özetini `UzuvSonucu` olarak geri döndürür. Üretim akışı `nn_ana`
nesnesini uzuvla paylaşmaz; `nn_ana` parametreleri yalnızca kontrollü hibrit
karşılaştırma araçlarında kullanılabilir. Uzuv kendi öğrenme durumunu ve
op-aile modelini günceller. `durum_raporu()` son görev penceresindeki başarı
oranı ve öğrenme birikimini ham ölçümlerle raporlar; fiziksel sağlık sınıfı
üretmez. Üst beyin, işçi tarafından yayımlanan kilitli anlık kopyayı okur;
ASM'nin canlı öğrenme geçmişini ana tikte taramaz.

## Sınıflar (Classes)

### SparseMemory

**Ne işe yarar:** 2 GiB sanal adres sınırına sahip, yalnızca erişilen baytları saklayan bellek.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

**Açık metodlar:**
- `read_u64`
- `write_u64`
- `snapshot`

**Özel metodlar:**
- `__init__`
- `_check`


### CurriculumLevel

**Ne işe yarar:** Bir müfredat seviyesinin yapılandırması.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

**Açık metodlar:**
- `allowed_registers`


### Task

**Ne işe yarar:** Öğrenme görevi: gizli programın (girdi → çıktı) eşlemesi.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol


### SolveResult

**Ne işe yarar:** Bir görevin çözüm sonucu.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol


### WeightTable

**Ne işe yarar:** Bağlamsal op-aile ağırlıkları: {baglam: {aile: [isabet, deneme]}}.

Ağırlık = (isabet + 1) / (deneme + 10). Görülmemiş bağlamda hepsi eşittir.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

**Açık metodlar:**
- `weights`
- `record_attempts`


### NNWeightBlender

**Ne işe yarar:** WeightTable ile nn_ana tahminlerini karıştıran sarmalayıcı.

BeamSearchSolver, weights.weights(ctx, families) çağırır.
Bu sınıf aynı arayüzü sunarken, mevcut deneyim ağırlıklarını
nn_ana'nın tahminleriyle blend eder.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

**Açık metodlar:**
- `set_context_keys`
- `report_result`
- `weights`

**Özel metodlar:**
- `__init__`


### LearningState

**Ne işe yarar:** Kalıcı öğrenme durumu (asm_ogren.json).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

**Açık metodlar:**
- `load`
- `save`


### Emulator

**Ne işe yarar:** Hızlı, bellek/bayrak/yığın desteği olan x86-64 emülatörü.

Durum sözlüğü: yazmaçlar + ZF/CF/OF + pc + bellek + yigin + rsp +
_label_pos + _halt.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

**Açık metodlar:**
- `label_positions`
- `fresh_state`
- `run`
- `matches`
- `score`
- `score_yogun`

**Özel metodlar:**
- `__init__`


### TaskGenerator

**Ne işe yarar:** Müfredat bazlı görev üretir; emülatörle üretir, AsmUzuv ile doğrular.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

**Açık metodlar:**
- `generate`

**Özel metodlar:**
- `__init__`
- `_selected_ops`
- `_reducible`


### BeamSearchSolver

**Ne işe yarar:** Aile ağırlıklarıyla kışmalı arama (beam search) ile çözüm üretir.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

**Açık metodlar:**
- `solve_bfs`
- `solve`

**Özel metodlar:**
- `__init__`
- `_selected_ops`
- `_limiti_sec`
- `_kayıtla_basarisizlik`
- `_verify_real_all`
- `_verify_independent`


### AssemblyLearner

**Ne işe yarar:** Zaman sınırlı öğrenme döngüsünü koordine eder.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

**Açık metodlar:**
- `solve_examples`
- `run`
- `durum_raporu`
- `report`

**Özel metodlar:**
- `__init__`


## Fonksiyonlar (Functions)

### _extract_registers()

**Ne işe yarar:** Assembly kod satırından kullanılan yazmaç isimlerini çıkarır.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

### _family_of()

**Ne işe yarar:** Kod satırına karşılık gelen op ailesini döndürür.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

### _mov_reg()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

### _mov_imm()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

### _binary_op()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

### _binary_imm()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

### _lea()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

### _shift_imm()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

### _unary()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

### _mem_write_imm()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

### _mem_read_reg()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

### _mem_write_reg()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

### build_ops()

**Ne işe yarar:** Tüm desteklenen (aile, kod, fonksiyon) op üçlüsünü döndürür.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

### _curriculum()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

### ops_for_level()

**Ne işe yarar:** Belirli seviyeye uygun op'ları filtreler (yazmaç isimleri de kontrol edilir).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

### _iliski_turu()

**Ne işe yarar:** Her çıktı kaydının hangi basit işlemle üretildiği tahmini.

Harfler: a=aynı, +=artır, -=azalt, 0=sıfırla, n=not, ?=diğer

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

### context_key()

**Ne işe yarar:** (fine_context, coarse_context) ikilisi döndürür.

fine: mevcut özel yazmaç/bayrak imzası.
coarse: seviye + işlem türü kalıbı (görülmemiş görevlerde fallback).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

### _gorev_ozellik_vektoru()

**Ne işe yarar:** Göreve özgü 48 boyutlu özellik vektörü üretir.

Dağılım:
  0-3:    Seviye one-hot (4 bit)
  4-9:    İlişki türü karakterleri (a,+,-,0,n,?) → 6 bit
  10-25:  Kullanılan yazmaçlar (16 bit)
  26-28:  Bayrak kullanımı (ZF, CF, OF) → 3 bit
  29-33:  Eğitim örneği sayısı (normalize) → 5 bit
  34-38:  Komut uzunluğu (normalize) → 5 bit
  39-43:  Çıktı değişim oranı → 5 bit
  44-47:  Bellek erişimi varlığı → 4 bit

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

### _prefix_to_nn_category()

**Ne işe yarar:** Detaylı op ön ekini (örn. 'add:rr', 'mov:[ra]-rb') nn_ana kategorisine çevirir.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

### nn_predict_op_weights()

**Ne işe yarar:** nn_ana'dan op ailesi öncelik skorları döndürür.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

---

### SymbolicFlowPruner

**Ne işe yarar:** `03_x64_flows_symbolic.jsonl` kaydından gelen akış işlemlerini önceliklendirir ve kanıtlanabilir bayrak çelişkilerini erken budar.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

**Açık metodlar:**
- `flow_ops(flow_id)` — belirli bir akış ID'sine ait op kümesini döndürür
- `should_prune(path_ops, *, level, mode, target_flow_id, current_flags, expected_flags)` — dalı kesilip kesilmeyeceğini ve nedeni döndürür (`(bool, str | None)`)

**Özel metodlar:**
- `__init__(flows)` — flow listesini yükler, op dizinini oluşturur
- `_normalize_op(op)` — op metnini normalize eder (ilk kelime, büyük harf)
- `_extract_flow_ops(flow)` — bir flow kaydından op isimlerini çıkarır

---

### ASMOgretimModel

**Ne işe yarar:** BFS çözümlerinden toplanan (özellik vektörü, op ailesi) çiftleriyle eğitilen basit bir op ailesi sınıflandırıcısıdır. `BeamSearchSolver` tarafından `nn_ana` olarak kullanılır.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

**Açık metodlar:**
- `tahmin_et(features, top_k)` — 48 boyutlu özellik vektöründen en olası op ailelerini döndürür
- `egit(X, y)` — özellik vektörleri ve hedef op aileleriyle modeli eğitir
- `kaydet(path)` / `yukle(path)` — modeli diske kaydeder / yükler

**Özel metodlar:**
- `__init__(feature_dim)` — modeli başlatır
- `_k nearest komşu tabanlı tahmin` — cosine benzerlik ile en yakın komşuları bulur

---

### _verified_family_evidence()

**Ne işe yarar:** Çözülen bir programdan op ailelerini çıkarır ve `WeightTable.record_attempts()` için kanıt sözlüğü üretir. Yalnızca çözümlü görevlerde çalışır; çözülememiş görevlerde boş sözlük döner.

**Nerede kullanılır:** `BeamSearchSolver._verify_real_all()` ve `AssemblyLearner.run()` içinde ağırlık güncellemesi için kullanılır.

---

### _cozum_aciklamasi()

**Ne işe yarar:** Çözüm programından insan tarafından okunabilir açıklama üretir. Her komut satırını op ailesine göre sınıflandırır ve kısa bir açıklama ile numaralandırır. `--coz-json` çıktısındaki `aciklama` alanı için kullanılır.

**Nerede kullanılır:** `main()` fonksiyonunda `--coz-json` çıktısı oluşturulurken çağrılır.

**Örnek çıktı:**
```
  1. add rax, 1 — aritmetik işlem (toplama/çıkarma/çarpma) gerçekleştirir
  2. mov rbx, rax — kaynak değerini hedef yazmac/belleğe kopyalar
```

### _dedup_uygun()

**Ne işe yarar:** Bir komut veya komut listesinin davranışsal tekrar budamasına uygun
olup olmadığını döner.

Kural: Akış kontrolü (jmp/jz/jnz/call/ret/push/pop/syscall) içeren
komutlar dedup imzasından dışlanır; çünkü aynı ara
durumu üretse de gerçekte farklı davranışlar sergileyebilirler.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

### score_yogun()

**Ne işe yarar:** Bir programın eğitim örnekleri üzerinde ürettiği benzersiz durum sayısını döner.

Aynı ara yazmaç durumunu (register + bellek) üreten farklı komut dizileri
beam'de tekrarlanamaz. Dönüş değeri: benzersiz durum sayısı / toplam örnek.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

### _bfs_yukle()

**Ne işe yarar:** esdeger_genel.coz_genel'i tembel yükler; bulunamazsa None (BFS kapalı kalır).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

### _bilgilendirici()

**Ne işe yarar:** Gerçek yeteneği ölçen görev mi?

Zor (nominal uzunluk >= ZOR_ESIK) ve ya çözülememiş ya da ZOR_ESIK veya daha
uzun bir programla çözülmüş. Daha kısa bir eşdeğeriyle çözülen (indirgenebilir)
görevler ve çözüm uzunluğu bilinmeyen eski kayıtlar sayılmaz.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

### seviye_karari()

**Ne işe yarar:** +1 = terfi, -1 = düşür, 0 = kal.

Karar yalnızca mevcut seviyedeki ardışık kalışa ve bilgilendirici (zor,
indirgenemez) görevlere bakar; kısa görevlerle şanslı bir seri terfi ettirmez.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

### compare()

**Ne işe yarar:** Aynı görevlerde düz arama (ağırlık hep 1) ile öğrenilmiş ağırlığı karşılaştırır.

Öğrenmez, kaydetmez.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

### build_parser()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol

### main()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: degerlendirme, esdeger, test_asm_arama, test_asm_solver, test_beam_atla, test_beam_atla_run, test_bfs_entegrasyon, test_esdeger, test_esdeger_genel, test_seviye_kontrol
