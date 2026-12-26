"""conftest.py — test izolasyonu için zeka.KOK/KLASOR geri yükleme.

Bazı test dosyaları zeka.KOK ve zeka.KLASOR'u geçici dizinlere yönlendirir
ve geri yüklemez. Bu, sonraki testlerin zeka.yol() çağrılarında yanlış
dizine bakmasına neden olur. Bu fixture her testten sonra değerleri geri yükler.
"""

import atexit
import zeka

_ORI_KOK = zeka.KOK
_ORI_KLASOR = zeka.KLASOR


def _restore_zeka_global():
    zeka.KOK = _ORI_KOK
    zeka.KLASOR = _ORI_KLASOR


atexit.register(_restore_zeka_global)


def pytest_runtest_teardown(item, nextitem):
    """Her testten sonra zeka.KOK/KLASOR'u orijinal değere döndür."""
    zeka.KOK = _ORI_KOK
    zeka.KLASOR = _ORI_KLASOR
