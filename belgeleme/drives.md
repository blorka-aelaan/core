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
- Baskın duygu yalnızca mutluluk, korku, güven ve merak arasından seçilir.

