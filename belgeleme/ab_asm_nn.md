# ab_asm_nn.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/ab_asm_nn.py`
- **Açıklama:** ab_asm_nn.py — ASM öğrenmesi için kalıcı A/B ölçüm betiği.

Koşullar
--------
nn_yok : AssemblyLearner ohne nöral beyin (sadece WeightTable / düz arama)
nn_var : mevcut nn_ana mimarisi (48-256-5) rastgele 48 boyutlu stim ile hibrit

Bu betik Adım 1'deki ölçümü tek komutla tekrarlanabilir kılar. seed'ler 1-5,
her koşulda ``--sn`` saniye kadar çalışır. Ağlı koşulda ``zeka/nn_deney_*.json``
dosyaları oluşur; ölçümden sonra silinir.

Kullanım:
    python3 ab_asm_nn.py               # 5 seed, 60 sn/koşul
    python3 ab_asm_nn.py --sn 120 --seeds 1,2,3,4,5

Çıktı: seed başarıyla tablo + koşul bazında ortalama ve standart sapma.

## Fonksiyonlar (Functions)

### calis()

**Ne işe yarar:** Tek (koşul, seed) deneyi çalıştırır ve sonuçları döndürür.

``root`` geçici dizine alınır çünkü AssemblyLearner``uzuv/asm_ogren.json``
ve AsmUzuv kök altına yazar. ``zeka/`` altındaki nn dosyaları ise sabit
konuma yazılır (noral_beyn.sabit), adlarıyla deneyden ayrıştırılır.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### temizle_deney_dosyalari()

**Ne işe yarar:** Ölçümden sonra oluşan geçici nn_deney_*.json dosyalarını siler.

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### ozet()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### main()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
