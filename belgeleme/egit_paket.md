# egit_paket.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/egit_paket.py`
- **Açıklama:** Paket beyinini dpkg'den eğit + DOĞRULA (ad-ayrık hold-out).

    python3 egit_paket.py            # eğit + rapor → zeka/paket.json
    python3 egit_paket.py --sorgu X  # "X ne işe yarar?" sorgusu

Etiketler dpkg'den gelir (kendi kendine gözetimli): dosya → paket.
Aynı ad hem eğitim hem testte OLMAYACAK (ad-ayrık) — aksi halde model
"ezberler", genelleme ölçülmez.

## Fonksiyonlar (Functions)

### main()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
