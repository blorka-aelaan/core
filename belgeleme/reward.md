# reward.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/reward.py`
- **Açıklama:** CORE reward — merkezi, yapılandırılabilir bileşik ödül hesaplayıcısı.

Tüm ödül bileşenleri tek sınıfın altında toplanır, main.py'den ayrıştırılır,
test edilebilir ve yapılandırılabilir hale getirilir.

Bileşenler:
  * sistem ödülü: gain − cost + veto + relief + merak + novel
  * acı & kurtuluş: pain_penalty, relief_bonus
  * üst-beyin ödülü: komut-amacı-hizalı bonus/ceza ([-1, +1] aralığına kırpılır)

## Sınıflar (Classes)

### OdulHesaplayici

**Ne işe yarar:** Merkezi ödül hesaplayıcısı.

Her bileşenin ağırlığı yapılandırılabilir. Tüm metodlar pure fonksiyon
gibidir — dış durum değiştirmez, sadece hesaplar ve döndürür.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, organism, test_learning_quality

**Açık metodlar:**
- `sistem_odulu`
- `dis_geribildirim_odulu`
- `aci_ve_kurtulus`
- `ust_beyn_odulu`
- `sensor_keşif_odulu`
- `hesapla`

**Özel metodlar:**
- `__init__`
- `_yukle_agirliklar`
- `_yenilik_odulu`
- `_dogrulanmis_komut_odulu`


## Fonksiyonlar (Functions)

### _as_float()

**Ne işe yarar:** Güvenli float dönüşümü: Any türünden gelen değeri float'a çevirir.

body.json / res sözlüklerindeki değerler Any olarak gelir; bu yardımcı
Pylance'ın float(Any) tür hatasını önler ve bozuk değerleri default'a düşürür.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, organism, test_learning_quality

### get_hesaplayici()

**Ne işe yarar:** Ödül hesaplayıcısı örneği döndürür.

cfg verildiğinde her seferinde yeni bir örnek oluşturulur (farklı
yapılandırmaların aynı anda kullanılabilmesi için). cfg verilmezse
önbellekli varsayılan örnek döndürülür.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, organism, test_learning_quality

### odul_hesapla()

**Ne işe yarar:** Hızlı çağrı: tek float ödül döndürür.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, organism, test_learning_quality
