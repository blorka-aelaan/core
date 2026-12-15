# journal.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/journal.py`
- **Açıklama:** CORE journal — şeffaflık katmanı.

Organizmanın gördüğü her uyaran, verdiği her karar ve yediği her enerji
append-only bir günlüğe yazılır. Gözlem asla organizmaya karışmaz.

## Sınıflar (Classes)

### Journal

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan, lifecycle, main, organism, test_golge_arsiv, test_lifecycle_archive, test_tezhah

**Açık metodlar:**
- `log`

**Özel metodlar:**
- `__init__`


## Fonksiyonlar (Functions)

### _brief()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan, lifecycle, main, organism, test_golge_arsiv, test_lifecycle_archive, test_tezhah

### replay()

**Ne işe yarar:** Günlüğü baştan oynat: python3 journal.py replay [journal.jsonl]

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan, lifecycle, main, organism, test_golge_arsiv, test_lifecycle_archive, test_tezhah

### arsivle()

**Ne işe yarar:** Günlüğü tarihli arşive taşı, yerine boş bırak (aynı disk → atomik).

Canlı süreç için güvenli: Journal.log dosyayı her çağrıda 'a' modunda
yeniden açar; taşımadan sonraki ilk yazı yeni günlüğü yaratır.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan, lifecycle, main, organism, test_golge_arsiv, test_lifecycle_archive, test_tezhah

### arsiv_temizle()

**Ne işe yarar:** Arsivdeki eski dosyalari sil (retansiyon). Doner: silinen sayisi.

max_gun: bu gunden eski dosyalar silinir (None -> kapali)
toplam_mb: toplam arsiv boyutu siniri (None -> kapali)
korunacak: en az bu kadar dosya SAKLANIR (yeniler silinmez)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: kullan, lifecycle, main, organism, test_golge_arsiv, test_lifecycle_archive, test_tezhah
