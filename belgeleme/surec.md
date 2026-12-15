# surec.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/surec.py`
- **Açıklama:** Local process and host telemetry for learning normal computer behavior.

Samples only aggregate process names and resource counters. PIDs, command-line
arguments, environment variables, and file contents are never retained.

## Kaynak baskısı politikası

`organism.py`, standart kütüphanedeki `resource_guard.py` denetimini her tikte
çağırır; ölçüm en fazla 30 saniyede birdir. `zeka/process_guard.json` yoksa
veya `enabled` kapalıysa hiçbir süreç sinyali gönderilmez. Portal, bu dosyaya
yalnızca doğrulanmış `allow_stop` süreç adlarını yazar.

RAM kullanımı `%90` veya üzerindeyse; ya da sistem CPU kullanımı `%100` düzeyinde
300 saniye sürerse, yalnızca allowlist'teki, aynı kullanıcıya ait, CORE süreç
ağacı dışında kalan en büyük kaynak tüketicisine `SIGTERM` gönderilebilir.
İki durdurma girişimi arasında en az beş dakika bırakılır. `sudo`, `SIGKILL`
ve süreç başlatma desteklenmez. Gerçek durdurma girişimleri denetim günlüğüne
süreç adı ve PID ile yazılır; rutin öğrenme telemetrisi PID saklamaz.

## Sınıflar (Classes)

### Surec

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, organism, test_surec

**Açık metodlar:**
- `tara`
- `tara_detay`
- `ornekle`
- `isle`
- `olcumle`
- `save`
- `load`

**Özel metodlar:**
- `__init__`
- `_ema`
- `_learn_system_metric`

