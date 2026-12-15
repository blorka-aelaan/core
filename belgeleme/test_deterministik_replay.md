# test_deterministik_replay.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/test_deterministik_replay.py`
- **Açıklama:** Deterministik replay testi: brain kayit/yukleme ve karar akisi.

Kontroller:
 1) save() yazip load() tekrar yuklediginde w/episodic/usage birebir geri doner
 2) Tekrarli load() kayitlari kopyalamaz (deterministik geri yukleme)
 3) Ayni seed ile olusturulmus iki beyin, ayni stimuli verildiğinde
    ayni karar dizisini uretir (decide deterministik)
Calistirma: python3 test_deterministik_replay.py

## Fonksiyonlar (Functions)

### kontrol()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
