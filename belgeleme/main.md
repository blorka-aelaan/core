# main.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/main.py`
- **Açıklama:** CORE main — kalp atışı.

Algıla → karar ver → hareket et → enerjiye bak → öğren.
Tek süreç, tek döngü, tek "ben".

   python3 main.py                 # sonsuza kadar yaşar (Ctrl+C ile uyur)
   python3 main.py --ticks 20      # 20 tik yaşayıp durur
   python3 main.py --quiet         # günlüğe yazar, konsola az baskı yapar

## Yeni Özellikler (2026-12-22)

### Vücut Haritası Entegrasyonu
`VucutHaritasi` oluşturulur ve komut kataloğundaki komutlar uygun vücut parçalarına dağıtılır. Journal'e `vucut_harita_olusturuldu` kaydı yazılır.

### Komut Öğrenme Entegrasyonu
`KomutOgrenme` oluşturulur ve komut kataloğu yüklenir. Sistemdeki tüm komutlar sırasıyla `--help` ile öğrenilmeye başlanır. Journal'e `komut_ogrenme_katalog_yuklendi` kaydı yazılır.

### Kapanış İyileştirmesi
`os._exit(0)` finally bloğunun içine taşındı, try/except bloğunun içine alındı. Organizmanın kapanışında tüm temizleme işlemleri (brain_save, dusunme_save, ust_beyn_save, surec_save, damak_save, komut_tehlike_save, guvenlik_save, paket_save, asm_ogren_save) gerçekleşir.

## Fonksiyonlar (Functions)

### load_config()

**Ne işe yarar:** Yapılandırma dosyasını yükler, kurallar.json'ı birleştirir.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### main()

**Ne işe yarar:** CORE ana yaşam döngüsünü başlatır ve yönetir.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
