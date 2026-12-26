# drives.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/drives.py`
- **Açıklama:** CORE drives — iç güdüler.

Açlık ve enerji organizmanın kendi içinden gelen tek güçtür.
Hiçbir amaç dışarıdan verilmez; doymak ve hayatta kalmak yeterlidir.

## Sınıflar (Classes)

### Drives

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, test_aliskanlik, test_beyin_kalici, test_homeostasis_exploration, test_stres

**Açık metodlar:**
- `alive`
- `pain`
- `in_danger`
- `needs_food`
- `safe_to_explore`
- `homeostaz_puani`
- `hayatta_kalma_modu`
- `uyari_modu`
- `update_hayatta_kalma`
- `tick`
- `spend`
- `consume`
- `spark`
- `beden_guncelle`
- `usb_yeni_cihaz_buldu`
- `ag_yeni_trafigi_buldu`
- `sikilan`
- `bins`
- `mood_etki`
- `state`

**Özel metodlar:**
- `__init__`
- `_mood_guncelle`

## Ruh hali güncellemesi

- Ruh hali enerji, açlık, acı, sıkılma ve beden baskısından her tikte yeniden hesaplanır; `act` günlüğüne yazılmadan hemen önce de tazelenir.
- `state()` ve `mood_etki()` ruh halini hesaplar ancak keşif oranı veya USB bonus zamanlayıcısını değiştirmez.
- Keşif oranı uyarlaması ve USB bonusunun azalması yalnızca `tick()` sırasında gerçekleşir.
- Baskın duygu yalnızca mutluluk, korku, güven, merak ve yaşam_istegi arasından seçilir.

## Yaşam İsteği (Will to Live)

`yasam_istegi` (0..1) organizmanın devam etme arzusunu modelleştirir:

- **Başlangıç:** 0.5 (nötr)
- **Her tikte:** hafif azalma (`yasam_istegi_decay = 0.002`)
- **Enerji yüksekse:** korunur / hafif artar
- **Enerji kritikse:** daha hızlı azalır
- **Hedef tamamlandığında:** +0.03 (içsel tatmin)
- **Ölüm riski yüksekse (>0.70):** -0.02 (korku/endişe)
- **Değerli miras varsa:** +0.01 * miras_degeri (mirası geçirmek için yaşamak)
- **Canlanma sonrası:** geçici temkin etkisi, yaşam isteği %10 düşer

**Erişim:**
- `drives.yasam_istegi_degeri` — güncel değer (0..1)
- `drives.yasam_istegi_kritik` — < 0.20 ise True (pasifleşme riski)
- `drives.yasam_istegi_guncelle(delta, neden)` — dışarıdan güncelleme

**Duygu üzerindeki etkisi:**
- Yaşam isteği düşükse: korku artar, mutluluk azalır, güven düşer
- Yaşam isteği yüksekse: tersi
- Düşük yaşam isteği: öğrenme daha temkinli olur (lr/epsilon düşer)
- Yüksek yaşam isteği: keşif oranı artar (epsilon yükselir)

