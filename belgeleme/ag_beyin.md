# ag_beyin.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/ag_beyin.py`
- **Açıklama:** Local network knowledge and bounded inventory learning.

Ag beyni komut/prosedur katalogunu komutun gosterdigi kanit ve sinirlariyla
tutar. Sinirli tarama sonuclari ve yalnizca calistigi dogrulanmis AG_TARA /
BENI_TARA komut sonuclari IP/MAC ve ham banner saklamadan, en fazla 512
ornek olarak kaydedilir. Uyku sirasinda `sleep_train_procedures()` bu
orneklerden komut verimi ve port/servis gozlemlerini konsolide eder. Port,
servis adi veya tekrar sayisi tek basina bir cihaz icin guven, dusmanlik ya
da zafiyet karari degildir.

## Sınıflar (Classes)

### AgBeyin

**Ne işe yarar:** Yerel ag prosedurlerini ogrenir ve sinirli kanit envanteri tutar.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: bench_ag_learning, organism, test_ag_beyin, test_ag_cevre_entegre

**Açık metodlar:**
- `cevre_modu`
- `cevre_baglanti_gozlemi`
- `save`
- `learn_traffic`
- `traffic_raporu`
- `next_due_in`
- `scan_if_due`
- `scan_next_step`
- `learn_local_knowledge`
- `learn_command_outcome`
- `sleep_train_procedures`
- `egit_sirano`
- `summary`
- `stimulus_tokens`

**Özel metodlar:**
- `__init__`
- `_kapsam_ayar`
- `_get_cevre`
- `_cevre_adim`
- `_load`
- `_fresh_data`
- `_scope`
- `_recent_scans`
- `_scan`
- `_step1_discovery`
- `_step2_port_scan`
- `_step3_msfconsole_plan`
- `_consolidate`
- `_learn_local_references`
- `_learn_tool_help`
- `_record_procedure_example`
- `_known_evidence`
- `_choose_probe`
- `_probe_reward`
- `_record_probe_result`
- `_record_failure`
- `_learn`
- `_sirala_onceligi`


## Fonksiyonlar (Functions)

### parse_nmap_xml()

**Ne işe yarar:** Return up IPv4 hosts and their open TCP ports from Nmap XML.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: bench_ag_learning, organism, test_ag_beyin, test_ag_cevre_entegre

### parse_avahi_output()

**Ne işe yarar:** Parse resolved Avahi records and discard records outside scan scope.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: bench_ag_learning, organism, test_ag_beyin, test_ag_cevre_entegre

### parse_ip_neigh()

**Ne işe yarar:** Return only IPv4 neighbors from the configured private scan scope.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: bench_ag_learning, organism, test_ag_beyin, test_ag_cevre_entegre
