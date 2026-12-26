"""Teşhis ağını sentetik sınır örnekleri ve journal kayıtlarıyla eğitir."""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from typing import List, Sequence, Tuple

import zeka
from dusunme import ALT_SINIFLAR, ANA_SINIFLAR, TESHIS_CIKIS_BOYUTU
from noral_beyn import NöralBeyn


def _hedef(ana_idx: int, alt_idx: int) -> List[float]:
    hedef = [0.0] * TESHIS_CIKIS_BOYUTU
    hedef[ana_idx] = 1.0
    hedef[3 + alt_idx] = 1.0
    return hedef


def _normal_ozellik() -> List[float]:
    return [
        0.75, 0.20, 0.10, 0.20,
        0.0, 1.0, 0.0,
        0.20, 0.20, 0.20,
        0.10, 0.10,
        0.0, 0.0, 0.0,
        0.0,
    ]


def _sentetik_ornek(ana_idx: int, alt_idx: int) -> List[float]:
    x = _normal_ozellik()
    if (ana_idx, alt_idx) == (1, 1):
        x[7], x[8], x[9] = 0.90, 0.90, 0.90
        x[12] = 0.0
        x[15] = 1.0
    elif (ana_idx, alt_idx) == (1, 2):
        x[4], x[5], x[6] = 1.0, 0.0, 0.0
        x[10], x[11] = 0.20, 0.40
        x[15] = 1.0
    elif (ana_idx, alt_idx) == (2, 3):
        x[8], x[9] = 0.20, 0.20
        x[6] = 1.0
        x[12] = -0.25
        x[15] = 1.0
    elif (ana_idx, alt_idx) == (2, 4):
        x[10], x[11] = 0.90, 0.80
        x[12] = -0.20
        x[15] = 1.0
    elif (ana_idx, alt_idx) == (2, 5):
        x[10], x[14] = 0.90, 0.80
        x[6] = 1.0
        x[15] = 1.0
    return x


def sentetik_veri(sayi: int = 3000, seed: int = 7) -> List[Tuple[List[float], List[float]]]:
    """Dengeli 6 geçerli ana/alt sınıf kombinasyonu üretir."""
    siniflar = ((0, 0), (1, 1), (1, 2), (2, 3), (2, 4), (2, 5))
    rng = random.Random(seed)
    veri = []
    for i in range(sayi):
        ana_idx, alt_idx = siniflar[i % len(siniflar)]
        x = _sentetik_ornek(ana_idx, alt_idx)
        for j in range(16):
            if j not in (12, 13, 14):
                x[j] = max(0.0, min(1.0, x[j] + rng.uniform(-0.025, 0.025)))
            else:
                x[j] = max(-1.0, min(1.0, x[j] + rng.uniform(-0.015, 0.015)))
        veri.append((x, _hedef(ana_idx, alt_idx)))
    return veri


def _journal_ozellik(kind: str) -> List[float]:
    x = _normal_ozellik()
    x[15] = 1.0
    if kind == "kullan_duraklama":
        x[6], x[8], x[9] = 1.0, 0.20, 0.20
        x[12] = -0.25
    elif kind == "hata":
        x[10], x[11], x[12] = 0.90, 0.70, -0.20
    elif kind == "uzuv_risk":
        x[10], x[11], x[12] = 0.95, 0.90, -0.20
    return x


def journal_verisi(yol: Path) -> List[Tuple[List[float], List[float]]]:
    """hata, kullan_duraklama ve uzuv_risk satırlarını teşhis örneğine dönüştürür."""
    veri = []
    if not yol.exists():
        return veri
    with yol.open("r", encoding="utf-8") as f:
        for satir_no, satir in enumerate(f, 1):
            try:
                kayit = json.loads(satir)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{yol}:{satir_no} geçersiz JSON") from exc
            kind = kayit.get("kind")
            if kind == "kullan_duraklama":
                hedef = _hedef(2, 3)
            elif kind in ("hata", "uzuv_risk"):
                hedef = _hedef(2, 4)
            else:
                continue
            veri.append((_journal_ozellik(kind), hedef))
    return veri


def dogruluk(
    model: NöralBeyn,
    veri: Sequence[Tuple[List[float], List[float]]],
) -> Dict[str, float]:
    ana_dogru = alt_dogru = tam_dogru = 0
    for x, hedef in veri:
        cikis = model.tahmin(x)
        ana_idx = max(range(3), key=lambda i: cikis[i])
        alt_idx = max(range(6), key=lambda i: cikis[3 + i])
        hedef_ana = max(range(3), key=lambda i: hedef[i])
        hedef_alt = max(range(6), key=lambda i: hedef[3 + i])
        ana_dogru += ana_idx == hedef_ana
        alt_dogru += alt_idx == hedef_alt
        tam_dogru += ana_idx == hedef_ana and alt_idx == hedef_alt
    n = max(1, len(veri))
    return {
        "ana": ana_dogru / n,
        "alt": alt_dogru / n,
        "tam": tam_dogru / n,
        "ornek": len(veri),
    }


def egit(
    ornek_sayisi: int = 3000,
    epoch: int = 100,
    seed: int = 7,
    journal_yol: Path = Path(__file__).resolve().parent / "journal.jsonl",
) -> Tuple[NöralBeyn, Dict[str, float]]:
    rng = random.Random(seed)
    veri = sentetik_veri(ornek_sayisi, seed=seed)
    veri.extend(journal_verisi(journal_yol))
    rng.shuffle(veri)
    ayir = max(1, int(len(veri) * 0.8))
    egitim, sinama = veri[:ayir], veri[ayir:]

    model = NöralBeyn(
        "teshis",
        [16, 24, 9],
        lr=0.20,
        momentum=0.9,
        seed=seed,
        çıkış_aktivasyon="sigmoid",
        kayıp="mse",
        kaydet_aralığı=100000,
    )
    model._başlat()
    for _ in range(epoch):
        rng.shuffle(egitim)
        for x, hedef in egitim:
            model.öğren(x, hedef, diske_yaz=False)
    return model, dogruluk(model, sinama)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ornek", type=int, default=3000)
    parser.add_argument("--epoch", type=int, default=100)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--journal", type=Path, default=Path(__file__).resolve().parent / "journal.jsonl")
    parser.add_argument("--cikti", type=Path, default=zeka.kayit("nn_teshis.json"))
    args = parser.parse_args()

    model, rapor = egit(args.ornek, args.epoch, args.seed, args.journal)
    args.cikti.parent.mkdir(parents=True, exist_ok=True)
    model.yol = args.cikti
    model.kaydet()
    print(json.dumps({
        "dogruluk": rapor,
        "model": str(args.cikti),
        "ana_siniflar": ANA_SINIFLAR,
        "alt_siniflar": ALT_SINIFLAR,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
