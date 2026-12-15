# kanit_dongu.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/kanit_dongu.py`
- **Açıklama:** kanit_dongu.py — periyodik öğrenme kanıtı döngüsü (salt okunur).

kanit_ogrenme.py'yi çalıştırır, 5 koşul sonucunu (✓/✗) zaman damgalı
olarak arsiv/kanit_gecmis.jsonl'a ekler. Journal ve brain'a dokunulmaz;
canlı organizma döngüsü etkilenmez. Cron ile 6 saatte bir çağrılır:

    0 */6 * * * cd /home/emrah/Genel/core && python3 kanit_dongu.py

Çıktı sonucu ayrıca stdout'a basılır (cron logu /tmp/kanit_dongu.log).

## Fonksiyonlar (Functions)

### calistir()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### main()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
