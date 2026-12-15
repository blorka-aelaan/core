"""Aelaan — bağımsız dosya izleme ve beyin modülü.

Kendi dosyalarını kataloglayan, hash/bo
yut/değişiklik takibi yapan, kendini tanıyan bir organizma katmanı.
Ana `katalog.py` sisteminden bağımsız çalışır; `aelaan/beyin.json` ve
`aelaan/egitim.jsonl` içinde kendi durumunu saklar.
"""

__version__ = "1.1.0"
__ad__ = "Aelaan"
__amac__ = "dosya izleme, değişim analizi, kendi-tanım"

from .imza import imzalar, karsilastir, etki_imzasi, etki_imzalari  # noqa: F401
