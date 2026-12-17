# 🧬 CORE — a learning, single-cell software organism

**CORE** is an experimental software organism that runs locally, responds to
internal drives and its configured environment, learns from outcomes, and
records its decisions. It is a software project—not a claim of consciousness
or subjective experience.

[Türkçe sürüm / Turkish version](#türkçe)

<p align="center">
  <img src="resim/1.png" width="22%" alt="CORE dashboard screenshot 1" />
  <img src="resim/2.png" width="22%" alt="CORE dashboard screenshot 2" />
  <img src="resim/3.png" width="22%" alt="CORE dashboard screenshot 3" />
  <img src="resim/4.png" width="22%" alt="CORE dashboard screenshot 4" />
</p>

## What CORE does

CORE runs a repeated perceive → decide → act → learn loop. Energy, hunger,
pain, curiosity, and observations provide context for its decisions. Outcomes
and important state changes are written to an append-only JSONL journal so
the system can be inspected and replayed.

The project is intentionally modular:

| Area | Responsibility |
|---|---|
| `main.py`, `organism.py` | Run the organism loop and coordinate its components |
| `brain.py`, `noral_beyn.py` | Learn lower-level actions and select higher-level commands |
| `drives.py`, `body.py` | Model internal drives, sensors, actions, and configured limits |
| `oz_hedef.py`, `hedef_kopru.py` | Track evidence-based goals and provide a small preference signal to action selection |
| `journal.py` | Record events and replay journal history |
| `door.py` | Provide a local command and feedback channel |
| `uzuv/` | Learn and evaluate bounded x86-64 input/output programs |
| `web/` | Provide the browser-based dashboard |
| `world/` | Store the local simulation environment, food, and recipes |

## Run locally

The Python core uses the standard library. Development tests use `pytest`;
the web dashboard has its own Node.js dependencies.

```bash
# Start the organism (0 ticks means run until interrupted)
python3 main.py

# Run a short, repeatable experiment
python3 main.py --ticks 50 --seed 7

# Send a message through the local door and watch journal events
python3 door.py send "hello CORE"
python3 door.py watch

# Run the Python test suite
python3 -m pytest -q
```

To run the dashboard in development mode:

```bash
cd web
npm install
npm run dev
```

The current Vite configuration listens on all network interfaces
(`0.0.0.0:5173`), not just localhost. Do not expose this development server to
untrusted networks. Dashboard write/manage endpoints require an API token and
are disabled when no token is configured.

See [`body.json`](body.json) for runtime configuration. Review the
configuration before running CORE on a machine whose data or services matter.

## Learning and memory

- **Outcome-based learning:** verified action outcomes and internal rewards
  provide learning signals. A help page or command description alone is not
  treated as proof that a task succeeded. The food-value model also learns
  from consumed food; selection accounts for remaining energy capacity and
  avoids exploration of foods currently predicted to be harmful.
- **Goal tracking:** persistent goals have measurable milestones. Progress
  and completion are based on observed metrics rather than a generated
  reflection alone.
- **Adaptive learning goals:** when there is enough informative ASM-task data
  and recent solve performance is low, CORE can create a measurable goal to
  improve that performance.
- **ASM learner:** `uzuv/asm_ogren.py` searches for x86-64 programs that match
  supplied input/output examples. Candidates are checked against held-out
  examples and, where applicable, the native machine. This is not a general
  operating-system troubleshooting or code-generation service.
- **Persistent state:** brain and learner state are stored locally. The
  journal provides an inspectable event history; it is not a substitute for
  backups.

Example ASM commands:

```bash
# Compare plain, weight-guided, and full learned-state search
python3 uzuv/asm_ogren.py --kiyas 30

# Solve examples from a JSON file
python3 uzuv/asm_ogren.py --coz-json task.json \
  --seviye 2 --azami-komut 4 --butce 40000 --zaman-asimi 30
```

The JSON input for `--coz-json` contains separate `training` and `validation`
arrays. For example:

```json
{
  "training": [
    {"input": {"rax": 2}, "output": {"rax": 3}}
  ],
  "validation": [
    {"input": {"rax": 5}, "output": {"rax": 6}}
  ]
}
```

The validation inputs must be distinct from the training inputs. The command
reports whether a solution was found and verified; it does not update the
long-term learner state through this example-solving interface.

## Environment and safety

- CORE's actions and resource limits are configured locally, including in
  `body.json`. Console and file operations are subject to the configured
  policies and budgets.
- Internet observation is disabled by default. If enabled, configure explicit
  HTTPS origins and review the restrictions in `body.json` before use.
- Local network observation is configurable. Use it only on networks and
  devices you own or are explicitly authorized to assess; do not broaden the
  configured scope to third-party systems.
- The door is intended as a local interface. Configure its address,
  authentication, and rate limits before exposing it beyond the host.
- Shock requests are queued and evaluated by the organism's safety component
  before application. They are not an unconditional energy-change command.
- Social learning is opt-in. Do not configure an exchange directory for
  instances or users who have not agreed to share learning summaries.

Configuration and runtime behavior can change. Treat the current source and
tests as authoritative when a description here differs from the implementation.

## Tests and contributions

Install the development test dependency and run the test suite:

```bash
python3 -m pip install -r requirements-dev.txt
python3 -m pytest -q
```

The Python suite covers learning and persistence, goal tracking, ASM search
and verification, environment observations, safety boundaries, and journal
replay. `pytest.ini` configures discovery of `test_*.py` and `*_test.py`
modules.

The dashboard also has focused Node.js tests. Run them from the repository
root with:

```bash
node --test web/server/*.test.js web/src/i18n.test.js
```

| Test files | What they check |
|---|---|
| `test_learning_quality.py`, `test_egit_ogrenme.py`, `test_uyku_egit.py`, `test_beyin_kalici.py`, `test_ust_kalicilik.py` | Learning signals, training quality, sleep-based consolidation, and model persistence |
| `test_sahne_sezgi.py`, `test_zamansal_kanal.py`, `test_homeostasis_exploration.py`, `test_merak.py`, `test_aliskanlik.py` | Scene perception, time-based signals, drives, exploration, and habits |
| `test_oz_hedef_kalici.py`, `test_oz_hedef_olcum.py`, `test_hedef_kopru.py`, `test_asm_status.py` | Evidence-based goals, measurements, persistence, and goal influence on action selection |
| `test_asm_solver.py`, `test_asm_arama.py`, `test_esdeger.py`, `test_esdeger_genel.py`, `test_asm_dogrula_rsp.py`, `test_bfs_entegrasyon.py`, `test_seviye_kontrol.py` | ASM candidate search, equivalence, register/flag behavior, independent validation, and difficulty progression |
| `test_gunluk_olcum.py`, `test_bench_ag_learning.py`, `test_organism_asm.py` | ASM benchmark reporting and integration with the organism |
| `test_body_safety.py`, `test_resource_guard.py`, `test_external_suggestion.py`, `test_guvenlik_training.py`, `test_social_learning.py` | File/command boundaries, resource policies, external requests, shock approval/training, and peer-knowledge validation |
| `test_ag_cevre.py`, `test_ag_cevre_entegre.py`, `test_ag_beyin.py`, `test_home_world.py` | Environment observation, scheduling and parsing, learned procedures, and web-observation restrictions |
| `test_deterministik_replay.py`, `test_lifecycle_archive.py`, `test_golge_arsiv.py`, `test_aelaan_izleyici.py` | Repeatable journal replay, archival lifecycle, shadow history, and source-tree monitoring |
| `web/server/api.test.js`, `web/server/api.door.test.js`, `web/src/i18n.test.js` | Dashboard API policy validation, door protocol handling, and language selection/persistence |

Bug reports and focused improvements are welcome. Please include the command
you ran, the relevant journal excerpt with secrets removed, and the expected
versus actual behavior. Avoid publishing tokens, personal data, or private
network details in issues or videos.

## Project layout

```text
core/
├── main.py                 # CLI entry point and application startup
├── organism.py             # Main organism loop and component integration
├── decision.py             # Action decision and selection flow
├── body.py, body.json      # Sensors, actions, limits, and runtime settings
├── drives.py               # Internal drives and homeostasis
├── brain.py                # Lower-level learning and action models
├── arabeyn.py              # Shared signals between decision layers
├── noral_beyn.py           # Higher-level command selection
├── ag.py                   # Command/tool learning
├── ag_cevre.py             # Local environment observations
├── ag_beyin.py             # Learned procedures and network knowledge
├── oz_hedef.py             # Persistent goals and progress
├── hedef_kopru.py           # Goal evidence used by action selection
├── journal.py              # Event journal, replay, and archival
├── door.py                 # Local command and feedback channel
├── uzuv/
│   ├── asm_ogren.py        # ASM task learner and evaluation commands
│   └── test_asm_arama.py   # Focused ASM search tests
├── web/
│   ├── server/             # Dashboard API and API tests
│   └── src/                # React dashboard and language selection
├── world/                  # Local simulation environment and recipes
├── belgeleme/              # Component, operation, and test documentation
├── resim/                  # Dashboard screenshots
├── test_*.py, *_test.py    # Python component and integration tests
├── pytest.ini              # Pytest discovery settings
└── requirements-dev.txt    # Development/test dependencies
```

---

# Türkçe

# 🧬 CORE — öğrenen tek hücreli yazılım organizması

**CORE**, yerel olarak çalışan; iç güdülerine ve yapılandırılmış çevresine
tepki veren, sonuçlardan öğrenen ve kararlarını kaydeden deneysel bir yazılım
organizmasıdır. Bu bir yazılım projesidir; bilinç veya öznel deneyim iddiası
değildir.

## CORE ne yapar?

CORE, algıla → karar ver → hareket et → öğren döngüsünü tekrarlar. Enerji,
açlık, acı, merak ve gözlemler kararlara bağlam sağlar. Sonuçlar ve önemli
durum değişiklikleri, incelenip yeniden oynatılabilen eklemeli JSONL günlüğüne
yazılır.

Proje modülerdir:

| Alan | Sorumluluk |
|---|---|
| `main.py`, `organism.py` | Organizma döngüsünü çalıştırır ve bileşenleri koordine eder |
| `brain.py`, `noral_beyn.py` | Alt seviye eylemleri öğrenir, üst seviye komutları seçer |
| `drives.py`, `body.py` | İç güdüleri, duyuları, eylemleri ve yapılandırılmış sınırları modeller |
| `oz_hedef.py`, `hedef_kopru.py` | Kanıta dayalı hedefleri izler ve eylem seçimine küçük bir tercih sinyali verir |
| `journal.py` | Olayları kaydeder ve günlük geçmişini yeniden oynatır |
| `door.py` | Yerel komut ve geri bildirim kanalı sağlar |
| `uzuv/` | Sınırlandırılmış x86-64 girdi/çıktı programlarını öğrenir ve değerlendirir |
| `web/` | Tarayıcı tabanlı panoyu sağlar |
| `world/` | Yerel simülasyon ortamını, yiyecekleri ve tarifleri tutar |

## Yerel çalıştırma

Python çekirdeği standart kütüphaneyi kullanır. Geliştirme testleri için
`pytest`, web panosu için ayrı Node.js bağımlılıkları gerekir.

```bash
# Organizmayı başlat (0 tik, durdurulana kadar çalışır)
python3 main.py

# Kısa ve tekrarlanabilir bir deney çalıştır
python3 main.py --ticks 50 --seed 7

# Yerel kapı üzerinden mesaj gönder ve günlük olaylarını izle
python3 door.py send "merhaba CORE"
python3 door.py watch

# Python testlerini çalıştır
python3 -m pytest -q
```

Panoyu geliştirme modunda çalıştırmak için:

```bash
cd web
npm install
npm run dev
```

Çalışma zamanı ayarları için [`body.json`](body.json) dosyasına bakın.
CORE’u önemli verileri veya servisleri bulunan bir makinede çalıştırmadan
önce yapılandırmayı gözden geçirin.

## Öğrenme ve hafıza

- **Sonuçtan öğrenme:** Doğrulanmış eylem sonuçları ve içsel ödüller öğrenme
  sinyali sağlar. Yardım sayfası veya komut açıklaması, tek başına görev
  başarısının kanıtı sayılmaz. Yiyecek değer modeli tüketilen yiyeceklerin
  gerçek sonucundan öğrenir; seçim kalan enerji kapasitesini hesaba katar ve
  zararlı olacağı tahmin edilen yiyecekleri keşif amacıyla seçmez.
- **Hedef takibi:** Kalıcı hedeflerin ölçülebilir kilometre taşları vardır.
  İlerleme ve tamamlanma, yalnızca yansıma önerisine değil gözlenen metriklere
  dayanır.
- **Uyarlanır öğrenme hedefleri:** Yeterli bilgilendirici ASM görevi verisi
  bulunduğunda ve yakın dönem çözüm başarısı düşük olduğunda CORE bu başarıyı
  artırmak için ölçülebilir bir hedef oluşturabilir.
- **ASM öğrenicisi:** `uzuv/asm_ogren.py`, verilen girdi/çıktı örneklerine uyan
  x86-64 programlarını arar. Adaylar ayrı doğrulama örnekleriyle ve mümkün
  olduğunda yerel makinede denetlenir. Bu, genel amaçlı işletim sistemi
  sorun giderme veya kod üretme hizmeti değildir.
- **Kalıcı durum:** Beyin ve öğrenici durumu yerel olarak saklanır. Günlük
  incelenebilir olay geçmişi sağlar; yedeklemenin yerini tutmaz.

ASM örnek komutları:

```bash
# Düz, ağırlıkla yönlendirilen ve tam öğrenilmiş aramayı karşılaştır
python3 uzuv/asm_ogren.py --kiyas 30

# JSON dosyasındaki örneklerle çözüm ara
python3 uzuv/asm_ogren.py --coz-json task.json \
  --seviye 2 --azami-komut 4 --butce 40000 --zaman-asimi 30
```

`--coz-json` girdisi, ayrı `training` ve `validation` dizileri içerir.
Örnek:

```json
{
  "training": [
    {"input": {"rax": 2}, "output": {"rax": 3}}
  ],
  "validation": [
    {"input": {"rax": 5}, "output": {"rax": 6}}
  ]
}
```

Doğrulama girdileri eğitim girdilerinden farklı olmalıdır. Komut bulunan ve
doğrulanan bir çözüm olup olmadığını bildirir; bu örnek çözme arayüzü uzun
vadeli öğrenici durumunu güncellemez.

## Çevre ve güvenlik

- CORE’un eylemleri ve kaynak sınırları `body.json` dâhil yerel
  yapılandırmayla belirlenir. Konsol ve dosya işlemleri yapılandırılmış
  politikalara ve bütçelere tabidir.
- İnternet gözlemi varsayılan olarak kapalıdır. Açılacaksa açık HTTPS
  origin’leri tanımlayın ve kullanmadan önce `body.json` içindeki sınırları
  inceleyin.
- Yerel ağ gözlemi yapılandırılabilir. Yalnızca sahibi olduğunuz veya
  değerlendirmek için açıkça yetkilendirildiğiniz ağ ve cihazlarda kullanın;
  yapılandırılmış kapsamı üçüncü taraf sistemlere genişletmeyin.
- Kapı yerel arayüz olarak tasarlanmıştır. Ana bilgisayarın dışına açmadan
  önce adres, kimlik doğrulama ve hız sınırı ayarlarını gözden geçirin.
- Şok istekleri kuyruğa alınır ve uygulanmadan önce organizmanın güvenlik
  bileşeni tarafından değerlendirilir; koşulsuz enerji düşürme komutu değildir.
- Sosyal öğrenme isteğe bağlıdır. Öğrenme özetlerini paylaşmayı kabul etmemiş
  örnekler veya kullanıcılar için ortak aktarım dizini yapılandırmayın.

Mevcut Vite yapılandırması geliştirme sunucusunu yalnızca localhost'ta değil,
tüm ağ arayüzlerinde (`0.0.0.0:5173`) dinletir. Bu sunucuyu güvenilmeyen
ağlara açmayın. Pano yazma/yönetim uçları API token'ı gerektirir; token
yapılandırılmadığında devre dışı kalırlar.

Yapılandırma ve çalışma davranışı değişebilir. Buradaki açıklama uygulamayla
çelişirse güncel kaynak kodunu ve testleri esas alın.

## Testler ve katkı

Geliştirme test bağımlılığını kurup testleri çalıştırın:

```bash
python3 -m pip install -r requirements-dev.txt
python3 -m pytest -q
```

Python testleri; öğrenme ve kalıcılık, hedef takibi, ASM arama/doğrulama,
çevre gözlemi, güvenlik sınırları ve günlük yeniden oynatmayı kapsar.
`pytest.ini`, `test_*.py` ve `*_test.py` kalıplarındaki dosyaları keşfeder.

Pano için ayrıca Node.js testleri vardır. Depo kök dizininden çalıştırın:

```bash
node --test web/server/*.test.js web/src/i18n.test.js
```

| Test dosyaları | Neyi denetler? |
|---|---|
| `test_learning_quality.py`, `test_egit_ogrenme.py`, `test_uyku_egit.py`, `test_beyin_kalici.py`, `test_ust_kalicilik.py` | Öğrenme sinyalleri, eğitim kalitesi, uyku sırasında pekiştirme ve model kalıcılığı |
| `test_sahne_sezgi.py`, `test_zamansal_kanal.py`, `test_homeostasis_exploration.py`, `test_merak.py`, `test_aliskanlik.py` | Sahne algısı, zamansal sinyaller, iç güdüler, keşif ve alışkanlıklar |
| `test_oz_hedef_kalici.py`, `test_oz_hedef_olcum.py`, `test_hedef_kopru.py`, `test_asm_status.py` | Kanıta dayalı hedefler, ölçümler, kalıcılık ve hedeflerin eylem seçimine etkisi |
| `test_asm_solver.py`, `test_asm_arama.py`, `test_esdeger.py`, `test_esdeger_genel.py`, `test_asm_dogrula_rsp.py`, `test_bfs_entegrasyon.py`, `test_seviye_kontrol.py` | ASM aday araması, eşdeğerlik, yazmaç/bayrak davranışı, bağımsız doğrulama ve zorluk ilerlemesi |
| `test_gunluk_olcum.py`, `test_bench_ag_learning.py`, `test_organism_asm.py` | ASM kıyaslama raporları ve organizmayla entegrasyon |
| `test_body_safety.py`, `test_resource_guard.py`, `test_external_suggestion.py`, `test_guvenlik_training.py`, `test_social_learning.py` | Dosya/komut sınırları, kaynak politikaları, dış istekler, şok onayı/eğitimi ve eş öğrenmesinin doğrulanması |
| `test_ag_cevre.py`, `test_ag_cevre_entegre.py`, `test_ag_beyin.py`, `test_home_world.py` | Çevre gözlemi, zamanlama ve ayrıştırma, öğrenilmiş yordamlar ve web gözlemi kısıtları |
| `test_deterministik_replay.py`, `test_lifecycle_archive.py`, `test_golge_arsiv.py`, `test_aelaan_izleyici.py` | Tekrarlanabilir günlük oynatma, arşiv yaşam döngüsü, gölge geçmişi ve kaynak ağacı izlemesi |
| `web/server/api.test.js`, `web/server/api.door.test.js`, `web/src/i18n.test.js` | Pano API politika doğrulaması, kapı protokolü ve dil seçimi/tercihin saklanması |

Hata bildirimleri ve kapsamı belirli iyileştirmeler memnuniyetle karşılanır.
Lütfen çalıştırdığınız komutu, gizli bilgiler çıkarılmış ilgili günlük
kesitini ve beklenen/gerçek davranışı ekleyin. Issue veya videolarda token,
kişisel veri ya da özel ağ ayrıntıları paylaşmayın.

## Proje dizinleri

```text
core/
├── main.py                 # CLI giriş noktası ve uygulama başlangıcı
├── organism.py             # Organizma döngüsü ve bileşen entegrasyonu
├── decision.py             # Eylem kararı ve seçim akışı
├── body.py, body.json      # Duyular, eylemler, sınırlar ve çalışma ayarları
├── drives.py               # İç güdüler ve homeostaz
├── brain.py                # Alt seviye öğrenme ve eylem modelleri
├── arabeyn.py              # Karar katmanları arasındaki ortak sinyaller
├── noral_beyn.py           # Üst seviye komut seçimi
├── ag.py                   # Komut ve araç öğrenmesi
├── ag_cevre.py             # Yerel çevre gözlemleri
├── ag_beyin.py             # Öğrenilmiş yordamlar ve ağ bilgisi
├── oz_hedef.py             # Kalıcı hedefler ve ilerleme
├── hedef_kopru.py          # Eylem seçiminde kullanılan hedef kanıtı
├── journal.py              # Olay günlüğü, yeniden oynatma ve arşiv
├── door.py                 # Yerel komut ve geri bildirim kanalı
├── uzuv/
│   ├── asm_ogren.py        # ASM görev öğrenicisi ve değerlendirme komutları
│   └── test_asm_arama.py   # ASM aramasına yönelik odaklı testler
├── web/
│   ├── server/             # Pano API'si ve API testleri
│   └── src/                # React panosu ve dil seçimi
├── world/                  # Yerel simülasyon ortamı ve tarifler
├── belgeleme/              # Bileşen, kullanım ve test belgeleri
├── resim/                  # Pano ekran görüntüleri
├── test_*.py, *_test.py    # Python bileşen ve entegrasyon testleri
├── pytest.ini              # Pytest keşif ayarları
└── requirements-dev.txt    # Geliştirme/test bağımlılıkları
```
