# social_learning.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/social_learning.py`
- **Açıklama:** Local, opt-in exchange of verified skill summaries between CORE instances.

## Sınıflar (Classes)

### SocialLearning

**Ne işe yarar:** Exchange small, allowlisted skill metrics; never exchange executable data.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: ag_beyin, test_social_learning

**Açık metodlar:**
- `exchange`
- `prior`
- `snapshot`

**Özel metodlar:**
- `__init__`
- `_load_config`
- `_load_memory`
- `_valid_stats`
- `_receive`
- `_save`

