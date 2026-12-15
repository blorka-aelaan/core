# golge_ek.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/golge_ek.py`
- **Açıklama:** golge_ek.py - golge.py icin bayrak/izin listesi tabanli ek denetimler.

Kullanım (golge.py içinde, `verb in YASAKLI_FIIL` kontrolünden hemen sonra):

    from golge_ek import ek_siniflandir
    ...
    r = ek_siniflandir(verb, args, tum)
    if r is not None:
        return r

None dönerse mevcut dallar aynen devam eder. Saf stdlib, ASCII-only.
Kendi testi: python3 golge_ek.py

## Fonksiyonlar (Functions)

### _curl()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: golge

### _nmap()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: golge

### _arp_scan()

**Ne işe yarar:** arp-scan --localnet: salt-okunur ağ keşfi; yalnızca izinli bayraklar.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: golge

### ek_siniflandir()

**Ne işe yarar:** (sinif, neden) veya None (mevcut dallara birak).

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: golge

### _test()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: golge
