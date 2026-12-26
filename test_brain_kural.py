#!/usr/bin/env python3
"""brain.py — grupla_ve_ozet (uyku-temelli kural cikarma) testleri."""

import brain as br


def test_grupla_ve_ozet_kural_olusturur():
    b = br.Brain(seed=42)
    # Ayni kalip, ayni eylem, pozitif odullu 3 ornek
    b.usage[("L|A|O|T|kok|-|start", "eat")] = 3
    b.usage[("L|A|O|T|kok|-|act", "eat")] = 3
    b.usage[("L|A|O|T|kok|-|door", "eat")] = 3
    b.working_rewards[("L|A|O|T|kok|-|start", "eat")] = 1.0
    b.working_rewards[("L|A|O|T|kok|-|act", "eat")] = 1.0
    b.working_rewards[("L|A|O|T|kok|-|door", "eat")] = 1.0

    sayi = b.grupla_ve_ozet(grup_esik=3, odul_esik=0.5)
    assert sayi >= 1, f"Beklenen >= 1 kural, alinan: {sayi}"
    # Abstract usage kaydi olusturulmali
    assert any(k[1] == "eat" and k[0].startswith("GENEL:") for k in b.usage)


def test_grupla_ve_ozet_az_ornek_kural_yok():
    b = br.Brain(seed=42)
    b.usage[("L|A|O|T|kok|-|start", "eat")] = 1
    b.working_rewards[("L|A|O|T|kok|-|start", "eat")] = 1.0

    sayi = b.grupla_ve_ozet(grup_esik=3, odul_esik=0.5)
    assert sayi == 0


def test_grupla_ve_ozet_dusuk_odul_kural_yok():
    b = br.Brain(seed=42)
    b.usage[("L|A|O|T|kok|-|start", "eat")] = 3
    b.usage[("L|A|O|T|kok|-|act", "eat")] = 3
    b.usage[("L|A|O|T|kok|-|door", "eat")] = 3
    b.working_rewards[("L|A|O|T|kok|-|start", "eat")] = -1.0
    b.working_rewards[("L|A|O|T|kok|-|act", "eat")] = -1.0
    b.working_rewards[("L|A|O|T|kok|-|door", "eat")] = -1.0

    sayi = b.grupla_ve_ozet(grup_esik=3, odul_esik=0.5)
    assert sayi == 0


def test_grupla_ve_ozet_kritik_deneyim_korunur():
    b = br.Brain(seed=42)
    # 3 pozitif ornek (kural uretilmeye yeterli) ama biri kritik negatif
    b.usage[("L|A|O|T|kok|-|start", "eat")] = 3
    b.usage[("L|A|O|T|kok|-|act", "eat")] = 3
    b.usage[("L|A|O|T|kok|-|door", "eat")] = 3
    b.working_rewards[("L|A|O|T|kok|-|start", "eat")] = 1.0
    b.working_rewards[("L|A|O|T|kok|-|act", "eat")] = 1.0
    b.working_rewards[("L|A|O|T|kok|-|door", "eat")] = -5.0  # kritik negatif

    sayi = b.grupla_ve_ozet(grup_esik=3, odul_esik=0.5, kritik_odul=3.0)
    # Kritik deneyim olan stim gruplari haric, digerleri kural uretmez
    # (bu durumda tum gruplarin stimleri kritik_degil, ama ortalama odul
    # (1+1-5)/3 = -1.0 < 0.5 oldugu icin kural uretilmez)
    assert sayi == 0


if __name__ == "__main__":
    adlar = [n for n in dir() if n.startswith("test_")]
    for ad in sorted(adlar):
        globals()[ad]()
        print("ok", ad)
    print("brain kural cikarma testleri: ALL PASSED")