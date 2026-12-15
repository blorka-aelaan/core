# egit_ag.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/egit_ag.py`
- **Açıklama:** egit_ag.py — AG_TARA/BENI_TARA öğrenmesini günlüften yeniden oynat (çevrimdışı).

Faz 1'in ölçüm + eğitim aracı. Ağ taraması (nmap/ping/ip) denemeleri
jurnalde kanıt olarak durur; bu betik o kanıtları toplar, raporlar ve
(beyne dokunulduğunda) ÖDÜL UYDURMADAN yeniden oynatır — jurnale o an
kaydedilen R aynen kullanılır (brain.hatira ile aynı ilke).

  python3 egit_ag.py              # rapor + AG tekrar oynat + beyne kaydet
  python3 egit_ag.py --rapor      # yalnızca rapor (beyne dokunmaz)
  python3 egit_ag.py --sifirdan   # beyin AG kanıtlarından yeniden kurulur
                                  # (eski dosya .egit_ag_yedek'e taşınır)
  python3 egit_ag.py --epok N     # tekrar oynatım turu (varsayılan 1)

Rapor iki kayıt türünden:
  kullan            → kapı bazlı deneme/kazanma (cmd:nmap / cmd:ping / ...)
  kullan_duraklama  → 3 denemede karşılanamayan hedef (ölü kapı adayı)

Not: yalnızca aktif journal.jsonl okunur (arşiv .gz'lar değil — hatira
da son pencereyi oynatır); journal döndüyse en güncel kanıt buradadır.

## Fonksiyonlar (Functions)

### gunlugu_oku()

**Ne işe yarar:** Jurnalin son penceresi (brain.hatira ile aynı okuma deseni).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_egit_ag

### rapor()

**Ne işe yarar:** Kapı bazlı deneme/kazanma + duraklama tablosu (AG_TARA + BENI_TARA).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_egit_ag

### tekrar_oynat()

**Ne işe yarar:** Verified, task-tagged AG/BENI command examples ile learn kayıtlarını oynat.

Ödül uydurulmaz: jurnale o an ne yazıldıysa o tekrarlanır. AG_TARA
dışı, görevi/sonucu doğrulanmamış veya komut olmayan kayıtlar atlanır.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_egit_ag

### main()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: test_egit_ag
