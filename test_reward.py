"""test_reward.py — OdulHesaplayici testleri.

OdulHesaplayici sınıfının tüm bileşenlerini test eder:
  * Sistem ödülü (sistem_odulu)
  * Acı ve kurtuluş (aci_ve_kurtulus)
  * Üst beyin ödülü (ust_beyn_odulu)
  * Öz-hedef / plan ödülü (hedef_odulu)
  * Dışsal geri bildirim ödülü (dis_geribildirim_odulu)
  * Donanim sensör keşif ödülü (sensor_keşif_odulu)
  * Yaşam isteği etkisi
  * Girdi doğrulama
  * Kümülatif ödül takibi (EMA)
"""

import pytest
from reward import OdulHesaplayici, odul_hesapla


class TestOdulHesaplayiciBaslangic:
    """OdulHesaplayici başlangıç değerleri testleri."""

    def test_varsayilan_agirliklar(self):
        """Varsayılan ağırlıkların doğru atandığından emin olur."""
        h = OdulHesaplayici()
        assert h.W_GAIN == 1.0
        assert h.W_COST == 1.0
        assert h.W_VETO == 1.0
        assert h.W_RELIEF == 0.4
        assert h.W_MERAK == 1.0
        assert h.W_NOVEL == 3.0
        assert h.W_NOVEL_CMD == 4.0
        assert h.W_BITE == 2.0
        assert h.W_REST_NEST == 1.0
        assert h.W_PAIN_PENALTY == 1.0
        assert h.W_RELIEF_BONUS == 1.0
        assert h.W_VERIFIED_SUCCESS == 2.0
        assert h.W_VERIFIED_FAILURE == 2.0
        assert h.W_DIS_SAL_GERIBILDIRIM == 1.0
        assert h.W_BEDEN_BASKI == 1.5
        assert h.W_YENI_KEŞIF == 2.0
        assert h.W_BEDEN_SAGLIK == 1.0
        assert h.W_SENSOR_KEŞIF == 2.0
        assert h.W_HEDEF_PLAN_ADIM == 1.5
        assert h.W_HEDEF_TAMAMLANDI == 5.0
        assert h.W_YASAM_ISTEGI == 1.0
        assert h.YASAM_ISTEGI_MIN_CARPAN == 0.5

    def test_odul_gecmisi_bos(self):
        """Yeni hesaplayıcıda ödül geçmişi boş olur."""
        h = OdulHesaplayici()
        assert len(h.odul_gecmisi) == 0
        assert h.ema_odul == 0.0


class TestSistemOdulu:
    """sistem_odulu() metodu testleri."""

    def test_temel_odul(self):
        """Temel sistem ödülü hesaplanmalı."""
        h = OdulHesaplayici()
        res = {"merak": 0.0, "yasam_istegi": 1.0}
        odul = h.sistem_odulu(
            gain=10.0, cost=2.0, veto=0.0, relief_done=0.0,
            res=res, act="wander"
        )
        # gain * 1.0 - cost * 1.0 + veto * 1.0 + relief * 0.4 + merak * 1.0
        # Yasam istegi 1.0 -> carpan = 1.0
        assert odul == pytest.approx(10.0 - 2.0 + 0.0 + 0.0 + 0.0, abs=0.01)

    def test_yasam_istegi_yuksek_odulu_azaltmaz(self):
        """Yüksek yaşam isteği ödülü azaltmamalı."""
        h = OdulHesaplayici()
        res_yuksek = {"merak": 0.0, "yasam_istegi": 1.0}
        res_dusuk = {"merak": 0.0, "yasam_istegi": 0.0}

        odul_yuksek = h.sistem_odulu(
            gain=10.0, cost=2.0, veto=0.0, relief_done=0.0,
            res=res_yuksek, act="wander"
        )
        odul_dusuk = h.sistem_odulu(
            gain=10.0, cost=2.0, veto=0.0, relief_done=0.0,
            res=res_dusuk, act="wander"
        )

        # Yaşam isteği yüksek olduğunda ödül daha yüksek olmalı
        assert odul_yuksek > odul_dusuk

    def test_yasam_istegi_dusuk_odulu_azaltir(self):
        """Düşük yaşam isteği ödülü azaltmalı."""
        h = OdulHesaplayici()
        res_yuksek = {"yasam_istegi": 1.0}
        res_dusuk = {"yasam_istegi": 0.0}

        odul_yuksek = h.sistem_odulu(
            gain=10.0, cost=2.0, veto=0.0, relief_done=0.0,
            res=res_yuksek, act="eat"
        )
        odul_dusuk = h.sistem_odulu(
            gain=10.0, cost=2.0, veto=0.0, relief_done=0.0,
            res=res_dusuk, act="eat"
        )

        # Yaşam isteği 0 olduğunda çarpan 0.5 olmalı
        assert odul_dusuk == pytest.approx(odul_yuksek * 0.5, abs=0.01)

    def test_sistem_odulu_sinirli(self):
        """Sistem ödülü [-5, 5] aralığında sınırlı olmalı."""
        h = OdulHesaplayici()
        res = {"merak": 0.0, "yasam_istegi": 1.0}

        # Çok büyük gain değeri - hesapla() üzerinden test
        sonuc = h.hesapla(
            gain=1000.0, cost=0.0, veto=0.0, relief_done=0.0,
            res=res, act="wander",
            in_danger=False, was_danger=False,
            pain=0.0, pain_penalty=4.0, relief_bonus=8.0,
        )
        assert sonuc["sistem"] <= 5.0

        # Çok büyük negatif cost değeri
        sonuc = h.hesapla(
            gain=0.0, cost=1000.0, veto=0.0, relief_done=0.0,
            res=res, act="wander",
            in_danger=False, was_danger=False,
            pain=0.0, pain_penalty=4.0, relief_bonus=8.0,
        )
        assert sonuc["sistem"] >= -5.0

    def test_yenilik_odulu(self):
        """Yenilik ödülü doğru hesaplanmalı."""
        h = OdulHesaplayici()
        res_yeni = {"novel": 1.0, "novel_cmd": True}
        res_yok = {"novel": 0.0, "novel_cmd": False}

        odul_yeni = h._yenilik_odulu(res_yeni, "cmd:ls")
        odul_yok = h._yenilik_odulu(res_yok, "cmd:ls")

        assert odul_yeni > odul_yok
        assert odul_yeni == pytest.approx(3.0 + 4.0, abs=0.01)  # W_NOVEL + W_NOVEL_CMD


class TestGirdiDogrulama:
    """Girdi doğrulama testleri."""

    def test_gecersiz_gain(self):
        """Geçersiz gain değeri ValueError fırlatmalı."""
        h = OdulHesaplayici()
        with pytest.raises(ValueError):
            h._validate_inputs(
                gain="gecersiz", cost=0.0, veto=0.0, relief_done=0.0,
                pain=0.0, pain_penalty=1.0, relief_bonus=1.0
            )

    def test_negatif_gain(self):
        """Negatif gain değeri ValueError fırlatmalı."""
        h = OdulHesaplayici()
        with pytest.raises(ValueError):
            h._validate_inputs(
                gain=-1.0, cost=0.0, veto=0.0, relief_done=0.0,
                pain=0.0, pain_penalty=1.0, relief_bonus=1.0
            )

    def test_gecersiz_pain(self):
        """Geçersiz pain değeri ValueError fırlatmalı."""
        h = OdulHesaplayici()
        with pytest.raises(ValueError):
            h._validate_inputs(
                gain=1.0, cost=0.0, veto=0.0, relief_done=0.0,
                pain="gecersiz", pain_penalty=1.0, relief_bonus=1.0
            )

    def test_gecersiz_pain_penalty(self):
        """Geçersiz pain_penalty değeri ValueError fırlatmalı."""
        h = OdulHesaplayici()
        with pytest.raises(ValueError):
            h._validate_inputs(
                gain=1.0, cost=0.0, veto=0.0, relief_done=0.0,
                pain=0.0, pain_penalty=-1.0, relief_bonus=1.0
            )


class TestHedefOdulu:
    """hedef_odulu() metodu testleri."""

    def test_bos_olay_listesi(self):
        """Boş olay listesi 0.0 döndürmelidir."""
        h = OdulHesaplayici()
        assert h.hedef_odulu([]) == 0.0
        assert h.hedef_odulu(None) == 0.0

    def test_plan_adimi_tamamlandi(self):
        """Plan adımı tamamlandığında küçük içsel ödül verilmeli."""
        h = OdulHesaplayici()
        olaylar = [{"hedef": "h1", "tamamlanan": True, "adim": "adim1"}]

        odul1 = h.hedef_odulu(olaylar, {"h1:adim1": 0})
        odul2 = h.hedef_odulu(olaylar, {"h1:adim1": 1})

        # İlk kez daha yüksek ödül, ikinci kez daha düşük (azalan getiri)
        assert odul1 > odul2
        assert odul1 > 0.0

    def test_hedef_tamamlandi(self):
        """Hedef tamamen bittiğinde büyük başarı ödülü verilmeli."""
        h = OdulHesaplayici()
        olaylar = [{"hedef": "h1", "durum": "tamamlandi"}]

        odul1 = h.hedef_odulu(olaylar, {"h1": 0})
        odul2 = h.hedef_odulu(olaylar, {"h1": 1})

        assert odul1 > odul2
        assert odul1 > 0.0
        assert odul1 <= 5.0  # W_HEDEF_TAMAMLANDI

    def test_toplam_sinirli(self):
        """Toplam ödül 50.0 ile sınırlı olmalı."""
        h = OdulHesaplayici()
        # Çok sayıda olay
        olaylar = [
            {"hedef": f"h{i}", "tamamlandi": True} for i in range(100)
        ]
        odul = h.hedef_odulu(olaylar, {})
        assert odul <= 50.0


class TestAciVeKurtulus:
    """aci_ve_kurtulus() metodu testleri."""

    def test_in_danger_ceza(self):
        """Tehlikede acı cezası uygulanmalı."""
        h = OdulHesaplayici()
        odul = h.aci_ve_kurtulus(
            reward=10.0, in_danger=True, was_danger=False,
            pain=0.5, pain_penalty=4.0, relief_bonus=8.0
        )
        # 10.0 - 0.5 * 4.0 * 1.0 = 10.0 - 2.0 = 8.0
        assert odul == pytest.approx(8.0, abs=0.01)

    def test_was_danger_kurtulus(self):
        """Tehlikeden çıkıldığında kurtuluş ödülü verilmeli."""
        h = OdulHesaplayici()
        odul = h.aci_ve_kurtulus(
            reward=0.0, in_danger=False, was_danger=True,
            pain=0.0, pain_penalty=4.0, relief_bonus=8.0
        )
        # 0.0 + 8.0 * 1.0 = 8.0
        assert odul == pytest.approx(8.0, abs=0.01)

    def test_normal_durum_degisim_yok(self):
        """Normal durumda ödül değişmemeli."""
        h = OdulHesaplayici()
        odul = h.aci_ve_kurtulus(
            reward=5.0, in_danger=False, was_danger=False,
            pain=0.0, pain_penalty=4.0, relief_bonus=8.0
        )
        assert odul == pytest.approx(5.0, abs=0.01)


class TestUstBeyinOdulu:
    """ust_beyn_odulu() metodu testleri."""

    def test_yok_komut_tehlikede_ceza(self):
        """Tehlikede 'yok' komutu ceza almalı."""
        h = OdulHesaplayici()
        odul = h.ust_beyn_odulu(
            reward=0.0, komut="yok",
            drives_state={"in_danger": True}
        )
        assert odul < 0.0

    def test_yok_guvenli_degil_ceza_yok(self):
        """Güvenli durumda 'yok' komutu ceza almaymalı."""
        h = OdulHesaplayici()
        odul = h.ust_beyn_odulu(
            reward=0.0, komut="yok",
            drives_state={"in_danger": False}
        )
        assert odul == 0.0

    def test_acil_yem_yuksek_aclik_bonus(self):
        """Yüksek açlıkta acil_yem komutu bonus almalı."""
        h = OdulHesaplayici()
        odul = h.ust_beyn_odulu(
            reward=0.0, komut="acil_yem",
            drives_state={"aclik_once": 60.0}
        )
        assert odul > 0.0  # 0.25 bonus

    def test_asm_ogren_basari_bonus(self):
        """ASM öğrenme başarısı bonus almalı."""
        h = OdulHesaplayici()
        odul = h.ust_beyn_odulu(
            reward=0.0, komut="asm_ogren",
            asm_son={"oturum_gorev": 10, "oturum_cozulen": 8}
        )
        # 0.4 * (8/10) - 0.1 = 0.32 - 0.1 = 0.22
        assert odul > 0.0


class TestKumulatifOdulTakibi:
    """Kümülatif ödül takibi testleri."""

    def test_ema_odul_guncellenir(self):
        """EMA ödülü her hesaplamada güncellenmeli."""
        h = OdulHesaplayici()
        assert h.ema_odul == 0.0
        assert len(h.odul_gecmisi) == 0

        h.hesapla(
            gain=10.0, cost=0.0, veto=0.0, relief_done=0.0,
            res={"yasam_istegi": 1.0}, act="wander",
            in_danger=False, was_danger=False,
            pain=0.0, pain_penalty=4.0, relief_bonus=8.0,
        )
        assert len(h.odul_gecmisi) == 1
        # Sistem ödülü [-5, 5] ile sınırlı, EMA = 0.1 * 5.0 = 0.5
        assert h.ema_odul == pytest.approx(0.5, abs=0.01)

    def test_ema_odul_degeri(self):
        """EMA ödülü doğru hesaplanmalı."""
        h = OdulHesaplayici()
        h.hesapla(
            gain=10.0, cost=0.0, veto=0.0, relief_done=0.0,
            res={"yasam_istegi": 1.0}, act="wander",
            in_danger=False, was_danger=False,
            pain=0.0, pain_penalty=4.0, relief_bonus=8.0,
        )
        # Sistem ödülü [-5, 5] ile sınırlı, EMA = 0.1 * 5.0 + 0.9 * 0.0 = 0.5
        assert h.ema_odul == pytest.approx(0.5, abs=0.01)

    def test_hesapla_ema_gunceller(self):
        """hesapla() çağrıldığında EMA güncellenmeli."""
        h = OdulHesaplayici()
        sonuc = h.hesapla(
            gain=10.0, cost=0.0, veto=0.0, relief_done=0.0,
            res={"yasam_istegi": 1.0}, act="wander",
            in_danger=False, was_danger=False,
            pain=0.0, pain_penalty=4.0, relief_bonus=8.0,
        )
        assert len(h.odul_gecmisi) == 1
        # Sistem ödülü [-5, 5] ile sınırlı, bu yüzden EMA = 0.1 * 5.0 = 0.5
        assert h.ema_odul == pytest.approx(0.5, abs=0.01)


class TestHesaplaToplam:
    """hesapla() toplam ödülü testleri."""

    def test_toplam_hesaplanir(self):
        """Toplam ödül hesaplanmalı."""
        h = OdulHesaplayici()
        sonuc = h.hesapla(
            gain=10.0, cost=2.0, veto=0.0, relief_done=0.0,
            res={"merak": 0.0, "yasam_istegi": 1.0}, act="eat",
            in_danger=False, was_danger=False,
            pain=0.0, pain_penalty=4.0, relief_bonus=8.0,
        )
        assert "toplam" in sonuc
        assert isinstance(sonuc["toplam"], float)

    def test_butun_bilesenler_dondurulur(self):
        """Tüm bileşenler döndürülmeli."""
        h = OdulHesaplayici()
        sonuc = h.hesapla(
            gain=10.0, cost=2.0, veto=0.0, relief_done=0.0,
            res={"merak": 0.0, "yasam_istegi": 1.0}, act="eat",
            in_danger=False, was_danger=False,
            pain=0.0, pain_penalty=4.0, relief_bonus=8.0,
        )
        assert "sistem" in sonuc
        assert "aci_kurtulus" in sonuc
        alt_beyin = sonuc["alt_beyin"]
        ust_beyn = sonuc["ust_beyn"]
        toplam = sonuc["toplam"]
        assert abs(toplam - (alt_beyin + ust_beyn)) < 0.01


class TestOdulHesaplaFonksiyonu:
    """odul_hesapla() fonksiyonu testleri."""

    def test_odul_hesapla_float_dondurur(self):
        """odul_hesapla() tek float ödül döndürmeli."""
        sonuc = odul_hesapla(
            gain=10.0, cost=2.0, veto=0.0, relief_done=0.0,
            res={"merak": 0.0, "yasam_istegi": 1.0}, act="wander",
            in_danger=False, was_danger=False,
            pain=0.0, pain_penalty=4.0, relief_bonus=8.0,
        )
        assert isinstance(sonuc, float)


# Kolay kullanım fonksiyonu import (zaten dosya başında import edildi)