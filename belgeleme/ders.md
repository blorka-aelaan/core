# ders.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/ders.py`
- **Açıklama:** ders — insan-gözlemcili düzeltme defteri.

Yanlış komut denemeleri bu dosyaya düşer:

    {"t":...,"hedef":"DOSYA_OKU","komut":"cmd:head","dogru":false,
     "ozet":"head: dizin hatası"}

Sen satır sonuna doğrusunu yazarsın (JSON bozulmaz, işaretleme ekle):

    ...} |dogrusu=cmd:wc

Organizma periyodik olarak dosyayı okur; düzeltmeyi doğrudan beyne işler
(keşiften değerli ödül) ve satırı |ok=1 ile işaretler — tekrar işlemez.
İki düzeltme arasına virgül konabilir: |dogrusu=cmd:wc,cmd:head

İlkeler:
  * insan düzeltmesi keşiften değerli (ODUL > kulland.py.ODUL)
  * yanlış komut ayrıca cezalandırılır (pekiştirme = yanlış değil, doğrusu)
  * yalnızca beyaz liste komutları kabul edilir (güvenlik)
  * atomik yazım: yarım satır asla okunmaz

Defter bir İŞ KUYRUĞUDUR, deneme arşivi değil:
  * yalnızca KEŞİF DEĞİL kestirim hatası yazılır (beyin emin olduğu
    halde yanıldıysa = gerçek bilgi boşluğu); keşif gürültüsü bedelini
    enerjiyle öder, defteri kirletmez (main.py mind.son_kesif'e bakar)
  * ham denemeler (hedef, komut) başına en fazla SIKISTIR_BAS tane
    açık örnek tutulur; fazlası arsiv/ders_*.jsonl'ye taşınır
  * tüm deneme geçmişi journal'daki "kullan" satırlarında kanıt olarak
    durur — sikistir() hiçbir şeyi yok etmez, yalnızca taşır

## Fonksiyonlar (Functions)

### _yol()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, organism

### toplu()

**Ne işe yarar:** Defterdeki AÇIK satırlarının tümüne aynı düzeltmeyi ekle.

İnsan toplu sözü: "şu hedefin doğrusu şudur" — işaretlenmemiş
her satıra |dogrusu=... ekler; oku() bir sonraki döngüde işler.
İşaretli satırlara dokunmaz (zaten öğrenilmiş/reddedilmiş).
→ (islenen_satir_sayisi)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, organism

### _sikistir_satirlar()

**Ne işe yarar:** Ham deneme satırlarını (hedef, komut) başına en fazla `bas`
taneyle sınırla → (kalan_satirlar, arsivlenecekler).

Yalnızca HAM satırlar sıkıştırılır: |dogrusu= (insan düzeltmesi
bekleyen) ve |ok=1|işaretli satırlara asla dokunulmaz.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, organism

### sikistir()

**Ne işe yarar:** Defter hijyeni: fazla ham örneği arsive taşı (silme, taşıma).

journal'daki "kullan" satırları tüm deneme geçmini kanıtladığı
için arşiv yalnızca disk alanını korur. → (tasinan, kalan_satir)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, organism

### yaz()

**Ne işe yarar:** Yanlış denemeyi deftere düş (append).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, organism

### _ayristir()

**Ne işe yarar:** (kayit, dogrusu, islenmis) — işaretleme JSON bozmadan satır sonunda.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, organism

### _gecerli()

**Ne işe yarar:** cmd:ön eki + beyaz liste (insan yazsa da güvenlik ihlal edilemez).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, organism

### oku()

**Ne işe yarar:** İşaretlenmemiş düzeltmeleri beyne işle, satırları |ok=1 ile boşa.

→ (islenen_sayi, atlanan_sayi)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, organism

### ozet()

**Ne işe yarar:** Defterdeki bekleyen (işaretlenmemiş ve düzeltme yazılmış) satır
sayısını döndür → (bekleyen, toplam_acik).

bekleyen  : insan |dogrusu= yazmış ama organizma henüz |ok=1
            yazmamış — bir sonraki ders.oku() çağrısında işlenecek.
toplam_acik: hiç düzeltme yazılmamış ham hata satırları —
             insan müdahalesi bekleniyor.

Bu sayıları periyodik journal kaydına yazmak, `door.py watch` ile
takip edilmesini sağlar: insan ne kadar bekliyor?

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, organism
