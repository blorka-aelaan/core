# imza.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/aelaan/imza.py`
- **Açıklama:** Aelaan Imza — AST tabanlı kod analizi.

Bir Python dosyasındaki her class ve def'in yapısal hash'ini hesaplar.
Yorum ve boşluk değişikliklerinden etkilenmez. Def yeniden adlandırıldığında
eski hash ile yeni hash aynı olduğu için "yeniden_adlandi" olarak tespit edilir.

Kullanım::

    from aelaan.imza import imzalar, karsilastir, etki_imzalari

    kaynak = open('body.py', encoding='utf-8').read()
    imz = imzalar(kaynak)
    print(len(imz))  # class ve def toplamı

    eski = imzalar(open('body_v1.py').read())
    yeni = imzalar(open('body_v2.py').read())
    fark = karsilastir(eski, yeni)
    print(fark['eklendi'], fark['silindi'], fark['degisti'], fark['yeniden_adlandi'])

    etki = etki_imzalari(kaynak)
    print(etki['Body.go'])  # {'okur': [...], 'yazar': [...], 'cagirir': [...]}

## Fonksiyonlar (Functions)

### _hash()

**Ne işe yarar:** Bir class/def düğümünün yapısal SHA-256 özetini (ilk 12 hane) döndürür.

Ad boşaltılarak hash'lenir; bu yüzden yeniden adlandırma hash'i değiştirmez.
Yorum ve boşluk AST'de yer almadığı için onları da etkilemez. Class için iç
def/class gövdeleri dışarıda bırakılır; sadece sınıfın kendi gövdesi hash'lenir.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: __init__

### imzalar()

**Ne işe yarar:** {'Body.read': 'hash', ...} - yorum ve bosluktan etkilenmez

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: __init__

### karsilastir()

**Ne işe yarar:** İki imza sözlüğünü (imzalar() çıktısı) karşılaştırır.

Döner: {'eklendi', 'silindi', 'degisti', 'yeniden_adlandi'}. Silinen bir adın
hash'i yeni eklenen bir adla aynıysa ikisi birden eklendi/silindi listesinden
çıkarılır ve (eski_ad, yeni_ad) çifti olarak 'yeniden_adlandi' altına yazılır.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: __init__

### etki_imzasi()

**Ne işe yarar:** Bir def'in statik etki imzasi: neyi okur, neyi yazar, kimi cagirir.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: __init__

### etki_imzalari()

**Ne işe yarar:** Her class/def için etki imzasi dondurur.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: __init__
