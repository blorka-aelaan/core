#!/usr/bin/env python3
"""gunluk_olcum.py — asm_ogren için günlük, eşleştirilmiş, BFS'siz öğrenme ölçümü.

degerlendirme.py'nin sabit sınavını (sinav_kumesi.json) ve çözücüsünü kullanır;
canlı sisteme dokunmaz (state dosyasının geçici kopyası üstünde çalışır) ve
BFS ön aşaması KAPALI koşar (ASM_BFS=0), yani yalnızca beam search ölçülür.

degerlendirme.py'ye eklenenler:
  * Eşleştirilmiş test: her koşul düz aramayla AYNI görevlerde karşılaştırılır;
    yalnızca uyuşmayan çiftlere bakılır (b: koşul çözdü/düz çözemedi,
    c: düz çözdü/koşul çözemedi) ve tam iki yönlü işaret testi p değeri verilir.
    Wilson aralıklarını üst üste koymaktan çok daha güçlüdür.
  * Görev başına çözüldü/çözülmedi bitleri saklanır (günler arası eşleştirme için).
  * Kod özeti (asm_ogren.py sha1) ve state boyutu kaydedilir; bir sıçrama olursa
    "kod mu değişti, state mi büyüdü" ayırt edilebilir.
  * Her koşuda gunluk_olcum.jsonl'e BİR satır eklenir (degerlendirme_gecmis.jsonl'e
    dokunmaz).
  * Bütçede çözülemeyen görevlerin deneme sayısı sansürlü sayılır; deneme
    karşılaştırması yalnızca iki koşulda da çözülen eşleşmiş görevleri kullanır.

Kullanım (core/ dizininde):
    python3 gunluk_olcum.py ol                      # tam ölçüm (bütçe 20000)
    python3 gunluk_olcum.py ol --butce 2000         # hızlı ölçüm
    python3 gunluk_olcum.py ol --butce 500,2000,20000   # bütçe taraması (rehberlik düşük bütçede görünür)
    python3 gunluk_olcum.py ol --state eski20k.json,eski100k.json,canli.json --butce 1000   # öğrenme eğrisi
    python3 gunluk_olcum.py ol --seviyeler 1,2
    python3 gunluk_olcum.py ol --taze 7,8,9         # farklı tohumlarda taze görevler
    python3 gunluk_olcum.py trend                   # geçmiş tablosu

Günlük çalıştırmak için (crontab -e):
    30 4 * * *  cd /home/emrah/Genel/core && python3 gunluk_olcum.py ol >> gunluk_olcum.log 2>&1

NOT: nn koşulu bilerek yok. degerlendirme.py main() nn için sabit [0.5]*48
vektörü geçiriyor (görev özelliği değil) ve kosul_coz içindeki yedek çağrı
_gorev_ozellik_vektoru(task) Task nesnesini training yerine veriyor; düzeltilene
kadar o koşul anlamlı bir şey ölçmez.
"""
from __future__ import annotations

import os

os.environ["ASM_BFS"] = "0"  # asm_ogren import edilmeden ÖNCE ayarlanmalı

import argparse  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import shutil  # noqa: E402
import sys  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402
from datetime import datetime  # noqa: E402
from pathlib import Path  # noqa: E402
from typing import Any, Dict, List, Optional  # noqa: E402

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import degerlendirme as D  # noqa: E402

# X64DatasetAdapter entegrasyonu — get_flows() üzerinden sembolik akışları ölçüm hattına al
try:
    from uzuv.x64_dataset_adapter import X64DatasetAdapter  # type: ignore
except ImportError:  # doğrudan betik olarak çalıştırıldığında
    from x64_dataset_adapter import X64DatasetAdapter  # type: ignore

# ASM öğrenme bileşenleri — SymbolicFlowPruner ve NNWeightBlender entegrasyonu
try:
    from uzuv.asm_ogren import (
        AssemblyLearner,
        BeamSearchSolver,
        Emulator,
        LearningState,
        NNWeightBlender,
        OPS,
        SymbolicFlowPruner,
        build_ops,
        ops_for_level,
    )
    from uzuv.asm_uzuv import AsmUzuv
except ImportError:  # doğrudan betik olarak çalıştırıldığında
    from asm_ogren import (
        AssemblyLearner,
        BeamSearchSolver,
        Emulator,
        LearningState,
        NNWeightBlender,
        OPS,
        SymbolicFlowPruner,
        build_ops,
        ops_for_level,
    )
    from asm_uzuv import AsmUzuv

# Nöral beyin (nn_ana) — nn koşulu için
try:
    from noral_beyn import NöralUstBeyn, KOMUTLAR, KOMUT_INDEKSI, SINYAL_BOYUT
except ImportError:  # pragma: no cover
    NöralUstBeyn = None  # type: ignore

OLCUM_YOLU = ROOT / "gunluk_olcum.jsonl"
KOSULLAR = ("duz", "agirlik", "tam", "nn")

# nn_ana ağırlık dosyası (NöralUstBeyn'in kaydettiği MLP ağırlıkları)
NN_ANA_YOLU = ROOT / "zeka" / "nn_ana.json"

# Sembolik akış kalıp önbelleği (get_flows() sonucu)
_FLOWS_CACHE: list[dict] | None = None


def _load_flows() -> list[dict]:
    """get_flows() üzerinden sembolik akışları yükler ve önbelleğe alır."""
    global _FLOWS_CACHE
    if _FLOWS_CACHE is None:
        try:
            _adapter = X64DatasetAdapter()
            _FLOWS_CACHE = _adapter.get_flows()
        except Exception:
            _FLOWS_CACHE = []
    return _FLOWS_CACHE


def _flow_early_prune(_code: str, _level: int) -> bool:
    """Legacy no-op; the daily benchmark does not call this helper.

    Flow pruning is implemented separately by the ASM solver. Counts printed
    by this script are task-program diagnostics, not active search pruning.
    """
    return False


def isaret_p(b: int, c: int) -> float:
    """Tam iki yönlü işaret testi (H0: b ve c eşit olasılıklı)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    kuyruk = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * kuyruk)


def canli_state_yolu(arg: Optional[str]) -> Path:
    if arg:
        return Path(arg)
    adaylar = [p for p in (ROOT / "zeka" / "asm_ogren.json",
                           ROOT / "uzuv" / "asm_ogren.json",
                           ROOT / "asm_ogren.json") if p.exists()]
    if not adaylar:
        sys.exit("asm_ogren.json bulunamadı; --state ile yolu ver.")
    return max(adaylar, key=lambda p: p.stat().st_mtime)


def kod_ozeti() -> str:
    h = hashlib.sha1()
    for yol in (ROOT / "uzuv" / "asm_ogren.py", ROOT / "uzuv" / "esdeger_genel.py"):
        if yol.exists():
            h.update(yol.read_bytes())
    return h.hexdigest()[:10]


def bitler(satirlar: List[Dict[str, Any]]) -> str:
    return "".join("1" if s["solved"] else "0" for s in satirlar)


def program_context_presence(
    training: List[Dict[str, Any]],
    level: int,
    programs: Dict[str, Any],
) -> Dict[str, bool]:
    fine, coarse = D.context_key(training, level)
    legacy_fine, _ = D.context_key(training)
    return {
        "fine": bool(programs.get(fine)),
        "coarse": bool(programs.get(coarse)),
        "legacy_fine": bool(programs.get(legacy_fine)),
    }


def cache_context_presence(
    training: List[Dict[str, Any]],
    level: int,
    programs: Dict[str, Any],
    primitives: Dict[str, Any],
) -> Dict[str, Dict[str, bool]]:
    program_presence = program_context_presence(training, level, programs)
    primitive_presence = program_context_presence(training, level, primitives)
    return {
        "programs": program_presence,
        "primitives": primitive_presence,
        "cache": {
            context: program_presence[context] or primitive_presence[context]
            for context in program_presence
        },
    }


def eslesik(taban: str, diger: str) -> Dict[str, Any]:
    b = sum(1 for x, y in zip(taban, diger) if x == "0" and y == "1")
    c = sum(1 for x, y in zip(taban, diger) if x == "1" and y == "0")
    n = len(taban)
    fark = (sum(1 for y in diger if y == "1") - sum(1 for x in taban if x == "1")) / n
    return {"b": b, "c": c, "fark": round(fark, 3), "p": round(isaret_p(b, c), 4)}


def yorum(e: Dict[str, Any]) -> str:
    if e["p"] < 0.05:
        return "ANLAMLI " + ("İYİ" if e["fark"] > 0 else "KÖTÜ")
    return "fark yok"


DENEME_ANAHTARLARI = ("attempts", "deneme", "denemeler", "n_deneme", "tries", "evals")


def deneme_say(satir: Dict[str, Any], butce: int) -> Optional[int]:
    """Return exact attempts for solved tasks; unresolved tasks are right-censored."""
    if not satir.get("solved"):
        return None
    for k in DENEME_ANAHTARLARI:
        v = satir.get(k)
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            return int(v)
    return None


def wilcoxon_p(x: List[float], y: List[float]) -> float:
    """Eşleştirilmiş Wilcoxon işaretli sıra testi (normal yaklaşım, süreklilik düzeltmeli).
    n<10 çift için yaklaşıktır; yalnızca yönü gösterir."""
    d = [b - a for a, b in zip(x, y) if b != a]
    n = len(d)
    if n == 0:
        return 1.0
    sirali = sorted(range(n), key=lambda i: abs(d[i]))
    rank = [0.0] * n
    i = 0
    bag = 0.0
    while i < n:
        j = i
        while j + 1 < n and abs(d[sirali[j + 1]]) == abs(d[sirali[i]]):
            j += 1
        r = (i + j) / 2 + 1
        for k in range(i, j + 1):
            rank[sirali[k]] = r
        t = j - i + 1
        bag += t ** 3 - t
        i = j + 1
    w = sum(r for r, v in zip(rank, d) if v > 0)
    ort = n * (n + 1) / 4
    var = n * (n + 1) * (2 * n + 1) / 24 - bag / 48
    if var <= 0:
        return 1.0
    z = max(0.0, abs(w - ort) - 0.5) / math.sqrt(var)
    return min(1.0, math.erfc(z / math.sqrt(2)))


def deneme_ozeti(
    taban: List[Optional[int]],
    diger: List[Optional[int]],
    taban_solved: List[bool],
    diger_solved: List[bool],
) -> Dict[str, Any]:
    """Compare exact attempts only where both paired tasks were solved."""
    if not (len(taban) == len(diger) == len(taban_solved) == len(diger_solved)):
        raise ValueError("paired attempt arrays must have equal lengths")
    paired = [
        (a, b) for a, b, solved_a, solved_b in
        zip(taban, diger, taban_solved, diger_solved)
        if solved_a and solved_b and a is not None and b is not None
    ]
    base = [a for a, _ in paired]
    comparison = [b for _, b in paired]
    return {
        "iki_taraf_cozuldu": len(paired),
        "sansurlu_taban": sum(not solved for solved in taban_solved),
        "sansurlu_diger": sum(not solved for solved in diger_solved),
        "deneme_bilgisi_eksik_taban": sum(
            solved and value is None for solved, value in zip(taban_solved, taban)
        ),
        "deneme_bilgisi_eksik_diger": sum(
            solved and value is None for solved, value in zip(diger_solved, diger)
        ),
        "ort_taban": round(sum(base) / len(base), 1) if base else None,
        "ort_diger": round(sum(comparison) / len(comparison), 1) if comparison else None,
        "ortanca_taban": sorted(base)[len(base) // 2] if base else None,
        "ortanca_diger": sorted(comparison)[len(comparison) // 2] if comparison else None,
        "daha_hizli": sum(1 for a, b in paired if b < a),
        "daha_yavas": sum(1 for a, b in paired if b > a),
        "p": round(wilcoxon_p(base, comparison), 4) if paired else None,
    }


def _tohumlari_ayristir(raw: Optional[str]) -> List[Optional[int]]:
    if raw is None:
        return [None]
    parts = raw.split(",")
    if any(not part.strip() for part in parts):
        raise ValueError("empty seed")
    try:
        return [int(part) for part in parts]
    except ValueError as exc:
        raise ValueError("seeds must be integers") from exc


def ol_bir(
    a: argparse.Namespace,
    state_yolu: Optional[str],
    butce: int,
    etiket: str,
    taze_tohum: Optional[int] = None,
    state_snapshot_id: Optional[str] = None,
) -> None:
    kaynak = canli_state_yolu(state_yolu)
    kosullar = [k for k in a.kosullar.split(",") if k in KOSULLAR]
    if "duz" not in kosullar:
        kosullar.insert(0, "duz")          # eşleştirme tabanı

    # nn_ana ağırlıklarını yükle (nn koşulu için)
    nn_ana = None
    if "nn" in kosullar:
        try:
            from noral_beyn import NöralBeyn as _NöralBeyn
            if NN_ANA_YOLU.exists():
                nn_ana = _NöralBeyn("nn_ana", [48, 16, 12], seed=7)
                nn_ana._yükle()
        except Exception:
            nn_ana = None

    stim_features_nn = [0.0] * 48  # nöral beyin stimülü (varsayılan nötr)

    with tempfile.TemporaryDirectory() as tmp:
        kopya = Path(tmp) / "asm_ogren.json"
        shutil.copy2(kaynak, kopya)         # canlı state'e yazılmasın
        state = D.state_yukle(str(kopya))
        asm = D.asm_olustur()
        if not D.SINAV_YOLU.exists():
            print("UYARI: sinav_kumesi.json yok; ilk kez üretiliyor "
                  "(eski geçmişle karşılaştırılamaz).")
        if taze_tohum is not None:
            # Hiç kaydedilmeyen, yepyeni görevler: kütüphane genelleme ölçümü.
            kayitlar = D.sinav_uret(asm, 30, taze_tohum)
            sinav_id = f"taze-{taze_tohum}"
        else:
            kayitlar, sinav_id = D.sinav_yukle_veya_uret(asm, 30, 42, False)
        seviyeler = ([int(x) for x in a.seviyeler.split(",") if x]
                     or sorted({k["level"] for k in kayitlar}))
        gorevler = [(k, D.gorev_olustur(k)) for k in kayitlar
                    if k["level"] in seviyeler]
        print(f"[{etiket}] sınav {sinav_id}: {len(gorevler)} görev, seviyeler {seviyeler}, "
              f"bütçe {butce}, BFS kapalı")

        cache_kapsami = [
            cache_context_presence(
                t.training, k["level"], state.programs, state.primitives
            )
            for k, t in gorevler
        ]
        kayitli_bayrak = [
            any(contexts["cache"].values()) for contexts in cache_kapsami
        ]
        bag: Dict[str, Any] = {}
        for lv in seviyeler:
            idx = [i for i, (k, _) in enumerate(gorevler) if k["level"] == lv]
            ts = [gorevler[i][1] for i in idx]
            weight_fine = [
                D.context_key(t.training, lv)[0] in state.weights.records
                for t in ts
            ]
            weight_coarse = [
                D.context_key(t.training, lv)[1] in state.weights.records
                for t in ts
            ]
            weight_legacy = [
                D.context_key(t.training)[0] in state.weights.records
                for t in ts
            ]
            program_fine = [
                cache_kapsami[i]["programs"]["fine"] for i in idx
            ]
            program_coarse = [
                cache_kapsami[i]["programs"]["coarse"] for i in idx
            ]
            program_legacy = [
                cache_kapsami[i]["programs"]["legacy_fine"] for i in idx
            ]
            primitive_fine = [
                cache_kapsami[i]["primitives"]["fine"] for i in idx
            ]
            primitive_coarse = [
                cache_kapsami[i]["primitives"]["coarse"] for i in idx
            ]
            primitive_legacy = [
                cache_kapsami[i]["primitives"]["legacy_fine"] for i in idx
            ]
            bag[str(lv)] = {
                "n": len(ts),
                "agirlik_baglami": sum(
                    fine or coarse or legacy
                    for fine, coarse, legacy in
                    zip(weight_fine, weight_coarse, weight_legacy)
                ),
                "agirlik_baglami_fine": sum(weight_fine),
                "agirlik_baglami_coarse": sum(weight_coarse),
                "agirlik_baglami_legacy_fine": sum(weight_legacy),
                "kayitli_cache": sum(kayitli_bayrak[i] for i in idx),
                "kayitli_program": sum(
                    any(cache_kapsami[i]["programs"].values()) for i in idx
                ),
                "kayitli_program_fine": sum(program_fine),
                "kayitli_program_coarse": sum(program_coarse),
                "kayitli_program_legacy_fine": sum(program_legacy),
                "kayitli_primitif": sum(
                    any(cache_kapsami[i]["primitives"].values()) for i in idx
                ),
                "kayitli_primitif_fine": sum(primitive_fine),
                "kayitli_primitif_coarse": sum(primitive_coarse),
                "kayitli_primitif_legacy_fine": sum(primitive_legacy),
            }

        # Görev programlarındaki akış eşleşmelerini say; bu, arama budaması değildir.
        flow_analiz = {
            "kapsam": "görev programı kalıp eşleşmesi; çözücü aramasında budama yapılmaz",
            "toplam_akis": len(_load_flows()),
            "seviye2_genelleme_adayi": 0,
            "tam_mod_erisik_akis": 0,
        }
        for lv in seviyeler:
            lv_tasks = [(k, t) for k, t in gorevler if k["level"] == lv]
            for k, t in lv_tasks:
                kod_str = t.code if hasattr(t, "code") and t.code else ""
                code_upper = kod_str.upper().replace(" ", "")
                # Seviye 2 görevlerinde akış ve işlem kalıbı eşleşmelerini say.
                if lv == 2:
                    for flow in _load_flows():
                        seq = flow.get("seq", [])
                        if not seq:
                            continue
                        first_op = seq[0].split()[0] if seq[0] and not seq[0].endswith(":") else ""
                        if first_op and first_op in code_upper:
                            if any(
                                kw in code_upper
                                for kw in ("DEC", "INC", "ADD", "SUB", "CMP", "TEST")
                            ):
                                flow_analiz["seviye2_genelleme_adayi"] += 1
                                break
                # Tam mod görevlerinde sınır/taşma akış kalıbı eşleşmelerini say.
                if lv == 4:
                    for flow in _load_flows():
                        flow_id = flow.get("id", "").upper()
                        if any(kw in flow_id for kw in ("CARRY", "BORROW", "BOUND")):
                            seq = flow.get("seq", [])
                            if seq:
                                first_op = seq[0].split()[0] if seq[0] and not seq[0].endswith(":") else ""
                                if first_op and first_op in code_upper:
                                    flow_analiz["tam_mod_erisik_akis"] += 1
                                    break

        sonuc: Dict[str, Any] = {}
        ham: Dict[str, str] = {}
        denemeler: Dict[str, List[Optional[int]]] = {}
        satir_anahtar: List[str] = []
        for kosul in kosullar:
            t0 = time.monotonic()
            nn_kwargs: Dict[str, Any] = {}
            if kosul == "nn" and nn_ana is not None:
                nn_kwargs = {"nn_ana": nn_ana, "stim_features": stim_features_nn}
            satirlar = D.kosul_coz(
                asm, gorevler, kosul, state, butce, a.saniye, **nn_kwargs
            )
            ham[kosul] = bitler(satirlar)
            if satirlar and not satir_anahtar:
                satir_anahtar = sorted(satirlar[0].keys())
            denemeler[kosul] = [deneme_say(s, butce) for s in satirlar]
            sonuc[kosul] = {
                "toplam": D.ozetle(satirlar),
                "seviye": {str(lv): D.ozetle([s for s in satirlar if s["level"] == lv])
                           for lv in seviyeler},
            }
            print(f"  {kosul}: {time.monotonic() - t0:.0f} sn")

        ciftler = {k: eslesik(ham["duz"], ham[k]) for k in kosullar if k != "duz"}
        deneme_cift: Dict[str, Any] = {}
        for k in kosullar:
            if k != "duz":
                deneme_cift[k] = deneme_ozeti(
                    denemeler["duz"],
                    denemeler[k],
                    [bit == "1" for bit in ham["duz"]],
                    [bit == "1" for bit in ham[k]],
                )
        # kayıtlı programı olduğu halde çözülmeyen görevler (tam koşulu)
        tani = {}
        if "tam" in ham:
            for lv in seviyeler:
                idx = [i for i, (k, _) in enumerate(gorevler) if k["level"] == lv]
                kay = [i for i in idx if kayitli_bayrak[i]]
                coarse_only = [
                    i for i in idx
                    if cache_kapsami[i]["cache"]["coarse"]
                    and not cache_kapsami[i]["cache"]["fine"]
                    and not cache_kapsami[i]["cache"]["legacy_fine"]
                ]
                tani[str(lv)] = {
                    "kayitli": len(kay),
                    "kayitli_ve_cozuldu": sum(ham["tam"][i] == "1" for i in kay),
                    "kayitsiz_ve_cozuldu": sum(ham["tam"][i] == "1" for i in idx if not kayitli_bayrak[i]),
                    "kayitsiz": len(idx) - len(kay),
                    "fine": sum(cache_kapsami[i]["cache"]["fine"] for i in idx),
                    "coarse": sum(cache_kapsami[i]["cache"]["coarse"] for i in idx),
                    "legacy_fine": sum(
                        cache_kapsami[i]["cache"]["legacy_fine"] for i in idx
                    ),
                    "program_fine": sum(
                        cache_kapsami[i]["programs"]["fine"] for i in idx
                    ),
                    "program_coarse": sum(
                        cache_kapsami[i]["programs"]["coarse"] for i in idx
                    ),
                    "program_legacy_fine": sum(
                        cache_kapsami[i]["programs"]["legacy_fine"] for i in idx
                    ),
                    "primitive_fine": sum(
                        cache_kapsami[i]["primitives"]["fine"] for i in idx
                    ),
                    "primitive_coarse": sum(
                        cache_kapsami[i]["primitives"]["coarse"] for i in idx
                    ),
                    "primitive_legacy_fine": sum(
                        cache_kapsami[i]["primitives"]["legacy_fine"] for i in idx
                    ),
                    "coarse_only": len(coarse_only),
                    "coarse_only_solved": sum(
                        ham["tam"][i] == "1" for i in coarse_only
                    ),
                }
        kayit = {
            "zaman": time.time(), "sinav_id": sinav_id, "butce": butce,
            "seviyeler": seviyeler, "kod": kod_ozeti(),
            "state": {
                "toplam_gorev": state.total_tasks, "max_seviye": state.max_level,
                "baglam": len(state.weights.records),
                "primitif": sum(len(v) for v in state.primitives.values()),
                "kayitli_program": sum(len(v) for v in state.programs.values()),
            },
            "state_snapshot_id": state_snapshot_id,
            "baglam_isabeti": bag,
            "sonuc": sonuc, "eslesik": ciftler, "bitler": ham,
            "deneme_eslesik": deneme_cift, "kayitli_tani": tani,
            "state_etiket": etiket, "satir_anahtarlari": satir_anahtar,
            "akıs_analizi": flow_analiz,
        }

    print(f"\n{'':8}" + "".join(f"{k:<22}" for k in kosullar))
    for lv in seviyeler:
        print(f"  S{lv:<5} " + "".join(
            f"{D.hucre(sonuc[k]['seviye'][str(lv)]):<22}" for k in kosullar))
    print(f"  {'TOPLAM':<6} " + "".join(
        f"{D.hucre(sonuc[k]['toplam']):<22}" for k in kosullar))
    print("\nsınav bağlamlarından state'te kayıtlı olanlar (tam koşulu bunlardan yararlanır):")
    for lv in seviyeler:
        b = bag[str(lv)]
        print(f"  S{lv}: ağırlık bağlamı {b['agirlik_baglami']}/{b['n']}, "
              f"kayıtlı çözüm önbelleği {b['kayitli_cache']}/{b['n']} "
              f"(program fine/coarse/eski={b['kayitli_program_fine']}/"
              f"{b['kayitli_program_coarse']}/{b['kayitli_program_legacy_fine']}; "
              f"primitive={b['kayitli_primitif_fine']}/"
              f"{b['kayitli_primitif_coarse']}/"
              f"{b['kayitli_primitif_legacy_fine']})")
    # Sembolik akış özeti
    print("\nsembolik akış tanısı (görev programı eşleşmeleri; aramada aktif değil):")
    print(f"  toplam akış kalıbı: {flow_analiz['toplam_akis']}")
    print(f"  seviye 2 genelleme adayı: {flow_analiz['seviye2_genelleme_adayi']}")
    print(f"  tam mod erişim akışı: {flow_analiz['tam_mod_erisik_akis']}")
    print("\ndüz aramaya karşı eşleştirilmiş test:")
    for k, e in ciftler.items():
        print(f"  {k:<8} fark {e['fark'] * 100:+.1f} puan | b={e['b']} c={e['c']} "
              f"p={e['p']} -> {yorum(e)}")
    print("\ndeneme sayısı (yalnızca iki koşulda da çözülen eşleşmiş görevler):")
    if deneme_cift:
        for k, e in deneme_cift.items():
            p_degeri = e["p"] if e["p"] is not None else "yok"
            print(
                f"  {k:<8} çift {e['iki_taraf_cozuldu']} | ort "
                f"{e['ort_taban']} -> {e['ort_diger']} | hızlı {e['daha_hizli']} "
                f"yavaş {e['daha_yavas']} | sansürlü düz={e['sansurlu_taban']} "
                f"koşul={e['sansurlu_diger']} | p={p_degeri}"
            )
    else:
        print("  düz koşul dışında karşılaştırılacak koşul yok")
    if tani:
        print("\nkayıtlı program tanısı (tam koşulu):")
        for lv, t in tani.items():
            print(
                f"  S{lv}: önbellek adayı olan {t['kayitli_ve_cozuldu']}/"
                f"{t['kayitli']} çözüldü (fine={t['fine']}, coarse={t['coarse']}, "
                f"eski-fine={t['legacy_fine']}; program={t['program_fine']}/"
                f"{t['program_coarse']}/{t['program_legacy_fine']}, primitive="
                f"{t['primitive_fine']}/{t['primitive_coarse']}/"
                f"{t['primitive_legacy_fine']}); coarse-only "
                f"{t['coarse_only_solved']}/{t['coarse_only']} çözüldü | "
                f"adayı olmayan {t['kayitsiz_ve_cozuldu']}/{t['kayitsiz']} çözüldü"
            )
    zam = sum(sonuc[k]["toplam"]["zaman_asimi"] for k in kosullar)
    hat = sum(sonuc[k]["toplam"]["hata"] for k in kosullar)
    if zam or hat:
        print(f"\nUYARI: {zam} zaman aşımı, {hat} istisna (sonuçlar etkilenmiş olabilir).")
    with open(OLCUM_YOLU, "a", encoding="utf-8") as f:
        f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
    print(f"\nkaydedildi: {OLCUM_YOLU.name}")


def ol(a: argparse.Namespace) -> None:
    """Run all seeds and budgets from fixed snapshots of the requested state files."""
    butceler = [int(x) for x in str(a.butce).split(",") if x]
    state_args: List[Optional[str]] = [x for x in (a.state or "").split(",") if x] or [None]
    try:
        tohumlar = _tohumlari_ayristir(a.taze)
    except ValueError:
        sys.exit("--taze virgülle ayrılmış tam sayı tohumları olmalı (örn. 7,8,9).")
    with tempfile.TemporaryDirectory(prefix="asm-olcum-state-") as tmp:
        snapshots: List[tuple[str, str, str]] = []
        for index, state_arg in enumerate(state_args):
            source = canli_state_yolu(state_arg)
            snapshot = Path(tmp) / f"state-{index}.json"
            shutil.copy2(source, snapshot)
            digest = hashlib.sha256(snapshot.read_bytes()).hexdigest()
            label = f"{source.parent.name}/{source.name}"
            snapshots.append((str(snapshot), label, digest))

        for seed in tohumlar:
            for snapshot, label, digest in snapshots:
                for budget in butceler:
                    ol_bir(a, snapshot, budget, label, seed, digest)


def trend(_: argparse.Namespace) -> None:
    if not OLCUM_YOLU.exists():
        sys.exit("gunluk_olcum.jsonl yok; önce `ol` çalıştır.")
    satirlar = [json.loads(x) for x in OLCUM_YOLU.read_text(encoding="utf-8").splitlines() if x]
    print(f"{'tarih':<12}{'sınav':<13}{'kod':<12}{'görev':>8} {'bütçe':>6}  "
          f"{'düz':>6}  {'ağırlık (fark, p)':<24}{'tam (fark, p)':<24}")
    for r in satirlar:
        t = datetime.fromtimestamp(r["zaman"]).strftime("%m-%d %H:%M")
        s = r["sonuc"]

        def oran(k: str) -> str:
            return f"{s[k]['toplam']['oran'] * 100:.0f}%" if k in s else "-"

        def hucre(k: str) -> str:
            if k not in r.get("eslesik", {}):
                return "-"
            e = r["eslesik"][k]
            return f"{oran(k)} ({e['fark'] * 100:+.0f}, p={e['p']})"
        print(f"{t:<12}{r['sinav_id']:<13}{r['kod']:<12}{r['state']['toplam_gorev']:>8} {r['butce']:>6}  "
              f"{oran('duz'):>6}  {hucre('agirlik'):<24}{hucre('tam'):<24}")
    print("\nİpucu: aynı bütçe + aynı kod özeti olan satırları karşılaştır; "
          "kod özeti değiştiyse sıçrama koddandır.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    alt = ap.add_subparsers(dest="komut", required=True)
    p = alt.add_parser("ol", help="sınavı koştur ve kaydet")
    p.add_argument("--state", help="asm_ogren.json yolu; virgülle birden fazla (öğrenme eğrisi için eski anlık kopyalar)")
    p.add_argument("--butce", default="20000",
                   help="tek değer ya da virgüllü liste (örn. 500,2000,20000); düşük bütçe rehberliği ayırt eder")
    p.add_argument("--saniye", type=float, default=60.0, help="görev başına zaman aşımı")
    p.add_argument("--seviyeler", default="", help="örn. 1,2 (varsayılan hepsi)")
    p.add_argument("--kosullar", default=",".join(KOSULLAR))
    p.add_argument("--taze", default=None, metavar="TOHUMLAR",
                   help="sabit sınav yerine virgülle ayrılmış tohumlarla taze görevler üret "
                        "(örn. 7,8,9; kaydedilmez)")
    p.set_defaults(f=ol)
    t = alt.add_parser("trend", help="geçmiş koşuların tablosu")
    t.set_defaults(f=trend)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
