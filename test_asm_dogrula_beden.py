"""pytest testleri für uzuv/asm_dogrula_beden.py.

Gerçek ASM doğrulamasını (as + ld + subprocess) kapsar:
  - gecerli kodun calismasi (tamam=True)
  - gecersiz kodun yakalanmasi (tamam=False + hata)
  - tahmin/gercek eslesme karsilastirmasi (eslesme True/False)
  - devre_disi modunun hala calismasi
"""

import os

from uzuv.asm_dogrula_beden import dene_beden, karsilastir_beden  # noqa: E402


def test_gecerli_basit_asm_tamam_true():
    """mov rax, 5 / ret derlenmeli, baglanmali ve basariyla calismali."""
    sonuc = dene_beden(kod="mov rax, 5\nret", zaman_asimi=2.0)

    assert sonuc["tamam"] is True
    assert sonuc["asama"] == "bitti"
    assert sonuc["hata"] is None
    assert sonuc["stdout"] == ""


def test_gecersiz_asm_tamam_false_ile_hata():
    """Gecersiz assembly derleme hatasi ile tamam=False dondurmelidir."""
    sonuc = dene_beden(kod="bu gecersiz bir assembly yonetimidir\n", zaman_asimi=2.0)

    assert sonuc["tamam"] is False
    assert sonuc["asama"] == "derleme"
    assert sonuc["hata"]


def test_karsilastir_eslesme_true():
    """Tahmin oracle ile eslesirse eslesme=True."""
    sonuc = {
        "tamam": True, "asama": "bitti", "hata": None,
        "stdout": "841037 (python3) R ...", "oracle": "841037 (python3) R ...",
        "eslesme": True,
    }
    carp = karsilastir_beden("841037 (python3) R ...", sonuc)

    assert carp["eslesme"] is True
    assert carp["fark"] is None


def test_karsilastir_eslesme_false():
    """Tahmin oracle ile eslesmezse eslesme=False ve fark doldurulur."""
    sonuc = {
        "tamam": True, "asama": "bitti", "hata": None,
        "stdout": "841037 (python3) R ...", "oracle": "baska bir deger",
        "eslesme": False,
    }
    carp = karsilastir_beden("841037 (python3) R ...", sonuc)

    assert carp["eslesme"] is False
    assert carp["fark"] is not None


def test_devre_disi_modu_hala_calisti(monkeypatch):
    """ASM_DOGRULA_BEDEN_DEVRE_DISI=1 ile fail-closed devre_disi dondurulur."""
    monkeypatch.setenv("ASM_DOGRULA_BEDEN_DEVRE_DISI", "1")
    sonuc = dene_beden(kod="mov rax, 5\nret")

    assert sonuc["tamam"] is False
    assert sonuc["asama"] == "devre_disi"
    assert sonuc["oracle"] is None
    assert sonuc["eslesme"] is None
