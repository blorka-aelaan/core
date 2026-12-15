# training.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/training.py`
- **Açıklama:** CORE training — kendi-kendine eğitim motoru.

Journal'dan toplanan (sinyal_vektörü, komut_idx, ödül) tripleleriyle
MLP'yi tekrarlayan (batch) eğitir. Door/ağ mesajları da eğitim
girdisi olarak kullanılır; komut artık el ile yazılmıyor, öğreniliyor.

Çalışma şekli:
  1. main.py, ust.sec() çağrısında (sinyal, komut, kaynak) bilgisini
     'ust_beyn_sec' olarak journal'a yazar.
  2. Komut uygulandığında 'kullan' kaydıyla ödül gelir.
  3. SelfTrainer journal'ı okur, (sinyal, komut_idx, ödül) tripleleri
     derler ve MLP'yi tekrar tekrar eğitir (batch epochs).
  4. Door mesajları journal'da 'door_inbox' olarak kalır; sonraki
     sec() çağrısı sinyalde bu bağlamı içerdiği zaman AI,
     door mesajına göre komut seçmeyi öğrenir.

## Sınıflar (Classes)

### SelfTrainer

**Ne işe yarar:** Journal tabanlı kendi-kendine eğitim.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, test_learning_quality

**Açık metodlar:**
- `set_cmd_resolver`
- `start`
- `stop`
- `train`
- `stats`

**Özel metodlar:**
- `__init__`
- `_loop`
- `_collect`
- `_gecerli_ornek`

