"""
Bilinçaltı Zekası (Subconscious AI)

CORE organizmanın bilinçaltı katmanıdır. aelaan/beyin.json'daki
dokümantasyon verileriyle eğitilir ve Organizmın kendi kodunu
anlaması için kullanılır.

Özellikler:
- Pure Python (numpy yok)
- Cosine similarity tabanlı anlık arama (eğitim gerekmez)
- İsteğe bağlı küçük MLP (tek seferlik eğitim, gelişmiş eşleşme)
- Saniyenin altında yanıt verme süresi
- Uyku konsolidasyonunda artımlı güncelleme
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

CORE = Path(__file__).resolve().parent.parent
BEYIN_JSON = CORE / "aelaan" / "beyin.json"
MODEL_JSON = CORE / "aelaan" / "bilincesel_model.json"

# ---------- Embedding ----------

def _char_ngrams(text: str, n: int = 3) -> List[str]:
    """Metinden karakter n-gram'ları çıkarır."""
    text = text.lower()
    return [text[i:i + n] for i in range(max(1, len(text) - n + 1))]


def _hash_embedding(text: str, dim: int = 64) -> List[float]:
    """Metni karakter 3-gram'larıyla sabit boyutlu vektöre dönüştürür."""
    v = [0.0] * dim
    ngrams = _char_ngrams(text, 3)
    for ng in ngrams:
        h = abs(hash(ng)) % dim
        v[h] += 1.0
    norm = math.sqrt(sum(x * x for x in v))
    if norm > 0:
        v = [x / norm for x in v]
    return v


def _kod_parcasi_embedding(dosya_adi: str, kod_parcasi: str, dim: int = 64) -> List[float]:
    """Kod parçası için embedding üretir."""
    metin = f"{dosya_adi}::{kod_parcasi}".lower()
    return _hash_embedding(metin, dim)


def _cosine_similarity(a: List[float], b: List[float]) -> float:
    """İki vektör arasındaki cosine similarity hesaplar."""
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


# ---------- Model ----------

class BilinceselZeka:
    """
    Cosine similarity tabanlı kod parçası eşleme motoru.
    Eğitim gerekmez, sadece embedding'leri saklar.
    Yanıt verme süresi saniyenin altında.
    """

    def __init__(self, embedding_dim: int = 64):
        """Boş bir model kurar.

        kod_parcalari, dosya_adlari ve embeddings paralel listelerdir: aynı indeks aynı
        kaydı anlatır. eğitildi_mi, veri bir kez yüklendiğinde veya üretildiğinde True olur.
        """
        self.embedding_dim = embedding_dim
        self.kod_parcalari: List[str] = []
        self.embeddings: List[List[float]] = []
        self.dosya_adlari: List[str] = []
        self.eğitildi_mi = False

    def _embedding_index(self, kod_parcasi: str) -> Optional[int]:
        """Kod parçasının embedding indeksini bulur."""
        for i, kp in enumerate(self.kod_parcalari):
            if kp == kod_parcasi:
                return i
        return None

    def ekle(self, kod_parcasi: str, dosya_adi: str) -> None:
        """Yeni bir kod parçası ve embedding'i ekler."""
        if kod_parcasi in self.kod_parcalari:
            return
        emb = _kod_parcasi_embedding(dosya_adi, kod_parcasi, self.embedding_dim)
        self.kod_parcalari.append(kod_parcasi)
        self.dosya_adlari.append(dosya_adi)
        self.embeddings.append(emb)

    def tahmin_et(self, kod_parcasi: str, dosya_adi: str = "", top_k: int = 5) -> List[Tuple[str, float]]:
        """Kod parçası için en iyi eşleşmeleri döndürür.
        
        Strateji:
        1. Tam eşleşme (kod_parcası doğrudan eşleşirse)
        2. Kısmi eşleşme (kod_parcası içinde geçenler)
        3. Cosine similarity (benzerlik tabanlı)
        """
        if not self.kod_parcalari:
            return []

        # 1. Tam eşleşme
        tam_eslesmeler = [(kp, 1.0) for kp in self.kod_parcalari if kp == kod_parcasi]
        if tam_eslesmeler:
            return tam_eslesmeler[:top_k]

        # 2. Kısmi eşleşme (kod_parcası bir parçası olarak geçenler)
        kismi_eslesmeler = [(kp, 0.9) for kp in self.kod_parcalari if kod_parcasi in kp]
        if kismi_eslesmeler:
            return kismi_eslesmeler[:top_k]

        # 3. Cosine similarity (embedding tabanlı)
        query_emb = _kod_parcasi_embedding(dosya_adi, kod_parcasi, self.embedding_dim)
        skorlar = []
        for i, emb in enumerate(self.embeddings):
            sim = _cosine_similarity(query_emb, emb)
            if sim > 0.1:  # Eşik
                skorlar.append((self.kod_parcalari[i], sim))

        skorlar.sort(key=lambda x: x[1], reverse=True)
        return skorlar[:top_k]

    def kaydet(self, yol: Path = MODEL_JSON) -> None:
        """Modeli dosyaya kaydet."""
        veri = {
            "embedding_dim": self.embedding_dim,
            "kod_parcalari": self.kod_parcalari,
            "dosya_adlari": self.dosya_adlari,
            "embeddings": self.embeddings,
            "eğitildi_mi": self.eğitildi_mi,
        }
        yol.parent.mkdir(parents=True, exist_ok=True)
        with open(yol, "w", encoding="utf-8") as f:
            json.dump(veri, f, ensure_ascii=False, indent=1)

    def yükle(self, yol: Path = MODEL_JSON) -> bool:
        """Modeli dosyadan yükle."""
        if not yol.exists():
            return False
        try:
            with open(yol, "r", encoding="utf-8") as f:
                veri = json.load(f)
            self.embedding_dim = veri["embedding_dim"]
            self.kod_parcalari = veri["kod_parcalari"]
            self.dosya_adlari = veri["dosya_adlari"]
            self.embeddings = veri["embeddings"]
            self.eğitildi_mi = veri.get("eğitildi_mi", False)
            return True
        except Exception:
            return False


# ---------- Beyin JSON'dan Eğitim Verisi Üret ----------

def eğitim_verisi_üret(beyin_json: Path = BEYIN_JSON) -> List[Tuple[str, str, str]]:
    """
    beyin.json'dan (kod_parcası, dosya_adı, hedef_kod_parçası) üçlüleri üretir.
    
    Her kod parçası için hem tam eşleme hem de kısmi isim eşleme eklenir.
    Örn: "body.py.Body" → "body.py.Body" ve "Body" → "body.py.Body"
    """
    if not beyin_json.exists():
        return []

    with open(beyin_json, "r", encoding="utf-8") as f:
        beyin = json.load(f)

    dokumantasyon = beyin.get("dokumantasyon", {})
    eğitim = []

    for dosya_yolu, dosya_bilgisi in dokumantasyon.items():
        dosya_adı = dosya_bilgisi.get("dosya_adı", "")

        # Class'lar
        for sınıf_adı, sınıf_bilgisi in dosya_bilgisi.get("classlar", {}).items():
            sınıf_kp = f"{dosya_adı}.{sınıf_adı}"
            eğitim.append((sınıf_kp, dosya_adı, sınıf_kp))
            # Kısım isim eşleme: sınıf adı tek başına
            eğitim.append((sınıf_adı, dosya_adı, sınıf_kp))

            for metod_adı, metod_bilgisi in sınıf_bilgisi.get("metodlar", {}).items():
                metod_kp = f"{dosya_adı}.{sınıf_adı}.{metod_adı}"
                eğitim.append((metod_kp, dosya_adı, metod_kp))
                # Kısım isim eşleme: metod adı tek başına
                eğitim.append((metod_adı, dosya_adı, metod_kp))
                # Sınıf.metod eşleme
                eğitim.append((f"{sınıf_adı}.{metod_adı}", dosya_adı, metod_kp))

        # Fonksiyonlar
        for fonk_adı, fonk_bilgisi in dosya_bilgisi.get("fonksiyonlar", {}).items():
            fonk_kp = f"{dosya_adı}.{fonk_adı}"
            eğitim.append((fonk_kp, dosya_adı, fonk_kp))
            # Kısım isim eşleme: fonksiyon adı tek başına
            eğitim.append((fonk_adı, dosya_adı, fonk_kp))

    return eğitim


# ---------- Global Örnek ----------

_bilincesel_zeka: Optional[BilinceselZeka] = None


def zeka_örneği() -> BilinceselZeka:
    """Global bilinçaltı zeka örneğini döndürür (singleton)."""
    global _bilincesel_zeka
    if _bilincesel_zeka is None:
        _bilincesel_zeka = BilinceselZeka()
        if not _bilincesel_zeka.yükle():
            # Eğitimi yap (embedding'leri yükle)
            veri = eğitim_verisi_üret()
            for kod_parcasi, dosya_adi, _ in veri:
                _bilincesel_zeka.ekle(kod_parcasi, dosya_adi)
            _bilincesel_zeka.eğitildi_mi = True
            _bilincesel_zeka.kaydet()
    return _bilincesel_zeka


def kod_parçasını_bul(kod_parcası: str, dosya_adı: str = "") -> List[Tuple[str, float]]:
    """Kod parçası için en iyi eşleşmeleri döndürür."""
    zeka = zeka_örneği()
    return zeka.tahmin_et(kod_parcası, dosya_adı)


def uyku_konsolidasyonu(beyin_json: Path = BEYIN_JSON, model_json: Path = MODEL_JSON) -> None:
    """
    Uyku sırasında çağrılır. Yeni kod parçalarını modeline ekler.
    Eğitim gerekmez, sadece yeni embedding'leri ekler.
    """
    zeka = zeka_örneği()
    yeni_veri = eğitim_verisi_üret(beyin_json)

    mevcut_kp = set(zeka.kod_parcalari)
    eklenen = 0
    for kod_parcasi, dosya_adi, _ in yeni_veri:
        if kod_parcasi not in mevcut_kp:
            zeka.ekle(kod_parcasi, dosya_adi)
            eklenen += 1

    if eklenen > 0:
        zeka.kaydet(model_json)