"""CORE lifecycle — doğum, uyku, ölüm ve kalıcılık yönetimi.

main.py'deki finally bloğu ve yaşam döngüsü işlemlerini ayrıştırır:
  * beyin / üst-beyin / diğer modellerin kaydedilmesi ve yüklenmesi
  * ölüm olayı ve kalibrasyon
  * kapı (door) durdurma ve temizlik
"""

from __future__ import annotations

import json
from typing import Any, Dict, Optional

import time
import json

import journal as journal_mod


class LifecycleManager:
    """Yaşam döngüsü ve kalıcılık yöneticisi."""

    def __init__(
        self,
        mind: Any,
        ust: Any,
        journal: Any,
        door: Any,
        drives: Any,
        sur: Any,
        dam: Any,
        guv: Any,
        paket_beyin: Any,
        kul: Any,
        dusun: Any,
        olum_ok: bool,
        olum_beyin: Any,
        cfg: Dict[str, Any],
        root: Any,
        brain_path: str,
        golge_yolu: str,
        journal_azami_mb: int,
        golge_azami_mb: int,
        selftrainer: Any,
        status_fn: Any,
        oz: Any = None,
        komut_ogrenme: Any = None,
        ziyaret_edilen_dizinler: Optional[set] = None,
    ) -> None:
        self.mind = mind
        self.ust = ust
        self.journal = journal
        self.door = door
        self.drives = drives
        self.sur = sur
        self.dam = dam
        self.guv = guv
        self.paket_beyin = paket_beyin
        self.kul = kul
        self.dusun = dusun
        self.oz = oz
        self.komut_ogrenme = komut_ogrenme
        self.ziyaret_edilen_dizinler = ziyaret_edilen_dizinler or set()
        self.olum_ok = olum_ok
        self.olum_beyin = olum_beyin
        self.cfg = cfg
        self.root = root
        self.brain_path = brain_path
        self.golge_yolu = golge_yolu
        self.journal_azami_mb = journal_azami_mb
        self.golge_azami_mb = golge_azami_mb
        self.selftrainer = selftrainer
        self.status_fn = status_fn

    # ------------------------------------------------------------------ kaydetme

    def save_all(self, tik: int) -> None:
        """Tüm modelleri diske kaydeder."""
        self.mind.save(self.brain_path)
        self.journal.log("brain_save", links=len(self.mind.w))
        if self.dusun is not None:
            self.dusun.save()
            self.journal.log("dusunme_save", samples=self.dusun.samples)
        if self.ust is not None:
            self.ust.save()
        try:
            from benlik import BenlikSnapshot
            benlik = BenlikSnapshot(self.root)
            oz = getattr(self, "oz", None)
            hedefler = oz.durum() if oz is not None and hasattr(oz, "durum") else {}
            asm = self.ust.asm_istatistik() if hasattr(self.ust, "asm_istatistik") else {}
            import sistem_hafiza
            sistem = sistem_hafiza.yukle()
            benlik.kaydet(tik=tik, kimlik={"brain_links": len(self.mind.w)}, hedefler=hedefler, asm=asm, sistem=sistem)
            self.journal.log("benlik_snapshot_save", yol=str(benlik.yol))
            zeka_dir = self.root / "zeka"
            plan_yolu = zeka_dir / "degisiklik_plani.jsonl"
            plan_sayisi = sum(1 for _ in plan_yolu.open(encoding="utf-8")) if plan_yolu.exists() else 0
            snapshot_sayisi = len(list((zeka_dir / "snapshot").glob("sistem_snapshot_*.json")))
            manifest_yolu = zeka_dir.parent / "surumler" / "surumler.json"
            surum_aktif = None
            if manifest_yolu.exists():
                import json as _json
                try:
                    surum_aktif = _json.loads(manifest_yolu.read_text(encoding="utf-8")).get("aktif_stable")
                except Exception:
                    surum_aktif = None
            self.journal.log("surum_yonetimi_kayit", aktif_stable=surum_aktif)
            self.journal.log("guvenli_sistem_kayit", plan=plan_sayisi, snapshot=snapshot_sayisi)
        except Exception:
            pass

        if self.ust is not None:
            try:
                asm_learner = self.ust.asm_sistemi()
                asm_learner.state.save()
                self.journal.log("asm_ogren_save",
                                 toplam_gorev=asm_learner.state.total_tasks,
                                 maks_seviye=asm_learner.state.max_level)
            except Exception:
                pass
            self.journal.log(
                "ust_beyn_save",
                samples=self.ust.samples,
                tik=self.ust.tik,
                dogrulama=[round(d, 2) for d in self.ust.dogrulama],
                reddedilen=self.ust.reddedilen,
                secim=self.ust.secim_sayilari,
            )
        if self.sur is not None:
            self.sur.save()
            self.journal.log("surec_save", ornek=self.sur.ornek, adet=len(self.sur.adet))

        if self.dam is not None:
            if self.dam.samples:
                if self.dam.save():
                    self.journal.log(
                        "damak_save", samples=self.dam.samples, kova=len(self.dam.n)
                    )
                else:
                    self.journal.log(
                        "damak_save_atlandi",
                        not_="dosya dışarıdan yeniden eğitilmiş, korundu",
                    )

        if self.kul is not None and self.kul.aktif:
            self.kul._komut_tehlike.save()
            self.journal.log(
                "komut_tehlike_save",
                samples=self.kul._komut_tehlike.samples,
                help=len(self.kul._komut_tehlike.help_aciklamalar),
            )

        # Komut öğrenme kalıcılığı: zeka/komut_ogrenme.json'a kaydet
        if self.komut_ogrenme is not None:
            komut_ogrenme_yol = self.root / "zeka" / "komut_ogrenme.json"
            try:
                self.komut_ogrenme.kaydet(komut_ogrenme_yol)
                self.journal.log(
                    "komut_ogrenme_kalicilik_kaydet",
                    ogrenilen=len(self.komut_ogrenme.öğrenilen_komutlar),
                    tamamlandi=self.komut_ogrenme.öğrenme_tamamlandı_mi,
                )
            except Exception:
                pass

        # Ziyaret edilen dizinler kalıcılığı
        if self.ziyaret_edilen_dizinler:
            ziyaret_yol = self.root / "zeka" / "ziyaret_edilen_dizinler.json"
            try:
                ziyaret_yol.parent.mkdir(parents=True, exist_ok=True)
                ziyaret_yol.write_text(
                    json.dumps(sorted(self.ziyaret_edilen_dizinler),
                               ensure_ascii=False, indent=2),
                    encoding="utf-8")
                self.journal.log(
                    "ziyaret_dizinler_kaydet",
                    adet=len(self.ziyaret_edilen_dizinler),
                )
            except Exception:
                pass

        if self.guv:
            self.guv.save()
            self.journal.log(
                "guvenlik_save", samples=self.guv.samples, kova=len(self.guv.n)
            )

        if self.paket_beyin:
            self.paket_beyin.save()
            self.journal.log(
                "paket_save",
                ornek=self.paket_beyin.ornek,
                bilgi=len(self.paket_beyin.bilgi),
            )

    # ------------------------------------------------------------------ ölüm

    def handle_death(
        self,
        args_ticks: int,
        state: Dict[str, Any],
        hedef: Optional[str],
    ) -> None:
        """Ölüm anında kalibrasyon ve günlük kaydı."""
        if not self.drives.alive:
            # Z3: ölüm anında kategori tahmini kayda
            try:
                if self.olum_ok and self.olum_beyin is not None:
                    _kat, _str = self.olum_beyin.tani(
                        {
                            "sinyal": "yok",
                            "kaynak": "guc",
                            "kim": "cekirdek",
                            "siddet": "kademeli",
                            "belirti": "kaynak_tukendi",
                            "onbelirti": "evet",
                        }
                    )[:2]
                    self.journal.log(
                        "olum_gercek",
                        kategori=_kat,
                        strateji=_str,
                        **self.status_fn(),
                    )
            except Exception:
                pass
            self.journal.log("death", note="enerji tükendi", **self.status_fn())
        elif state["ticks"] and args_ticks:
            self.journal.log("pause", note="tik doldu", **self.status_fn())

    # ------------------------------------------------------------------ arşivleme

    def arsivle_gunlukler(self, tik: int, hedef: Optional[str]) -> None:
        """Periyodik günlük arşivi ve gölge günlüğü boyut kontrolü."""
        if self.journal_azami_mb > 0 and tik % 200 == 0:
            try:
                from pathlib import Path
                mb = Path(self.journal.path).stat().st_size / 1e6
                if mb > self.journal_azami_mb:
                    arsiv_hedef = journal_mod.arsivle(self.journal.path)
                    if arsiv_hedef:
                        self.journal.log(
                            "journal_arsiv", mb=round(mb, 1), hedef=arsiv_hedef
                        )
            except OSError:
                pass

        if self.golge_azami_mb > 0 and tik % 200 == 0:
            try:
                from pathlib import Path
                mb = Path(self.golge_yolu).stat().st_size / 1e6
                if mb > self.golge_azami_mb:
                    arsiv_hedef = journal_mod.arsivle(self.golge_yolu)
                    if arsiv_hedef:
                        self.journal.log(
                            "golge_arsiv", mb=round(mb, 1), hedef=arsiv_hedef
                        )
            except OSError:
                pass

        # gunluk_olcum.jsonl boyut kontrolü (ASM ölçüm günlüğü)
        if tik % 200 == 0:
            try:
                from pathlib import Path
                _root = getattr(self, "root", None)
                if _root is None:
                    return
                olcum_yolu = Path(_root) / "gunluk_olcum.jsonl"
                if olcum_yolu.exists():
                    mb = olcum_yolu.stat().st_size / 1e6
                    if mb > 50:  # 50 MB üstü arşive al
                        arsiv_hedef = journal_mod.arsivle(olcum_yolu)
                        if arsiv_hedef:
                            self.journal.log(
                                "gunluk_olcum_arsiv",
                                mb=round(mb, 1),
                                hedef=arsiv_hedef,
                            )
            except OSError:
                pass

    # ------------------------------------------------------------------ kapatma

    def kapat(self) -> None:
        """Tüm kaynakları serbest bırakır ve kapıyı durdurur."""
        if self.selftrainer is not None:
            self.selftrainer.stop()
        if self.door is not None:
            self.door.stop()