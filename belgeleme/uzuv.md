# uzuv.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/uzuv.py`
- **Açıklama:** uzuv.py — Faz 2 uzuv beyini: "bu süreç ne?" sınıflandırması.

FAZ 1 (ag.py) ham gözlemi yazar; FAZ 2 burası: aynı veriden öğrenilmiş
bir model doğar. Kural TABLOSU YOK — etiketler dışsal öğretmenden gelir:

    govde      dosya sistemi  /proc/PID/exe yok (çekirdek ipliği)
    guvenli    dpkg           sistem dizini + dpkg'ye kayıtlı
    bilinmeyen dpkg yok       gölde dizin / dpkg'siz yol
    tehlikeli  İNSAN          uzuv.jsonl defteri: ... |sinif=tehlikeli

Model: özellik→sınıf frekansı (Laplace) — risk/guvenlik/dizin ailesi,
saf Python, dış bağımlılık yok. Eğitimi egit_uzuv.py yapar (uyku hattı
düzenli çalıştırır); ag.py canlı süreçleri bu modelle sınıflandırır —
gözlem Faz 2'de biter, aktüatör (karar) Faz 3'te organ oylamasıyla gelir.

Defter (human-in-the-loop, ders modelinin ikizi):
    evil /tmp/evil |sinif=tehlikeli    # belirli süreç
    bash *          |sinif=guvenli     # comm'un tüm exe varyantları

    python3 uzuv.py listele            # son çekimdeki bilinmeyenler
    python3 uzuv.py etiketle "x /tmp/x |sinif=tehlikeli"
Deftere yazılan etiket sonraki uyku eğitiminde öncelikli girer
(damga = defter mtime → uyku hattı anında tazeler).

## Sınıflar (Classes)

### Uzuv

**Ne işe yarar:** Risk ailesinin uzuv sürümü — tek fark: uzuv.json kalıcılığı.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_uzuv, main, organism

**Açık metodlar:**
- `save`
- `load`

**Özel metodlar:**
- `__init__`


### LIM

**Ne işe yarar:** CPU / RAM / disk limit izleyicisi — meta_öğrenme için kaynak baskı analizi.

Uzuv'ün dış uzuvu: komutun yaşam sistemindeki gerçek kaynak
etkisini ölçer. meta_ogrenme bu verileri okur:

  · Yüksek kaynak tüketen komutlar için daha agresif ceza
  · Sistem boşta (düşük kullanım) daha tutuk / hızlı keşif
  · Yüksek I/O komutları için epsilon yükselt (geçici çökün)

Platform bağımsız: /proc/meminfo yoksa 0; shutil.disk_usage her yerde.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_uzuv, main, organism

**Açık metodlar:**
- `cpu_pct`
- `ram_pct`
- `disk_pct`
- `durum`
- `adaptif_ceza`

**Özel metodlar:**
- `__init__`


## Fonksiyonlar (Functions)

### ozellikler()

**Ne işe yarar:** Süreç kaydı → özellik listesi (risk.py ile aynı sözleşme).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_uzuv, main, organism

### defter_oku()

**Ne işe yarar:** İnsan etiket defteri → {(comm, exe): sinif}; exe '*' = tümü.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_uzuv, main, organism

### etiket()

**Ne işe yarar:** İnsan defteri > zayıf oto-etiket (öğretmen hiyerarşisi).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_uzuv, main, organism

### son_cekim()

**Ne işe yarar:** Veri dosyasının son çekimindeki (sid) satırlar.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: egit_uzuv, main, organism
