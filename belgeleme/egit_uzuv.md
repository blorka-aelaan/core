# egit_uzuv.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/egit_uzuv.py`
- **Açıklama:** Uzuv beyinini FAZ 2 verisinden eğit + DOĞRULA (comm-ayrık hold-out).

    python3 egit_uzuv.py           # eğit + rapor → zeka/uzuv.json
    python3 egit_uzuv.py --seed 7  # farklı bölme

Etiketler dışsal: ilk_etiket (dosya sistemi / dpkg) + insan defteri
(uzuv.jsonl). Aynı COMM hem eğitim hem testte OLMAYACAK — süreç adı
ezberi değil, genelleme ölçülür (egit_paket.py ile aynı disiplin).
Eğitim verisi: uzuv_veri.jsonl + arsiv/uzuv_*.jsonl (aidat, satır
sayısı değil benzersiz süreç — 3 dakikalık çekimler aynı süreçleri
tekrarlar, (comm, exe, kullanıcı, paket) ile tekilleştirilir).

## Fonksiyonlar (Functions)

### satirlari_oku()

**Ne işe yarar:** Tüm uzuv verisini AKIŞKAN okur — ham satır listesi tutulmaz.

Eski biçim: 20 arşiv × 21MB (~440MB JSON) tek tek json.loads ile
`kayitlar` listesine yığılıyordu → ~2-3GB RSS → OOM kill (-9) ya da
300sn timeout (-1); model saatlerce tazelenemiyordu (canlı log:
uyku_bitti uzuv kod=-1/-9). Yeni biçim: her satır parse edilir
edilmez (comm,exe,kullanici,paket) anahtarıyla tekilleştirilir;
tekrar eden satır anında atılır. Tepe bellek ≈ benzersiz süreç
sayısı (binlerce küçük dict) — dört-ciglik bir fark.

Kaynak sırası: ESKİDEN YENİYE (arsiv/*, sonra canlı uzuv_veri.jsonl);
"ilk görülen kazanır" — chronology bozulmaz.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### main()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
