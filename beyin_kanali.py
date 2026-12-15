"""Immutable command/result envelopes shared by the brain and limb workers."""

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Mapping, Optional


@dataclass(frozen=True)
class UzuvKomutu:
    istek_id: int
    uzuv: str
    komut: str
    veri: Mapping[str, Any]

    def __post_init__(self) -> None:
        if (
            isinstance(self.istek_id, bool)
            or not isinstance(self.istek_id, int)
            or self.istek_id < 1
        ):
            raise ValueError("istek_id pozitif bir tamsayı olmalı")
        if (
            not isinstance(self.uzuv, str)
            or not self.uzuv
            or not isinstance(self.komut, str)
            or not self.komut
        ):
            raise ValueError("uzuv ve komut boş olamaz")
        if not isinstance(self.veri, Mapping):
            raise TypeError("komut verisi bir eşleme olmalı")
        object.__setattr__(self, "veri", MappingProxyType(dict(self.veri)))


@dataclass(frozen=True)
class UzuvSonucu:
    istek_id: int
    uzuv: str
    komut: str
    durum: str
    veri: Mapping[str, Any] = field(default_factory=dict)
    hata: Optional[str] = None

    def __post_init__(self) -> None:
        if (
            isinstance(self.istek_id, bool)
            or not isinstance(self.istek_id, int)
            or self.istek_id < 1
        ):
            raise ValueError("istek_id pozitif bir tamsayı olmalı")
        if (
            not isinstance(self.uzuv, str)
            or not self.uzuv
            or not isinstance(self.komut, str)
            or not self.komut
        ):
            raise ValueError("uzuv ve komut boş olamaz")
        if self.durum not in ("tamam", "hata"):
            raise ValueError("durum 'tamam' veya 'hata' olmalı")
        if not isinstance(self.veri, Mapping):
            raise TypeError("sonuç verisi bir eşleme olmalı")
        if self.durum == "hata" and not self.hata:
            raise ValueError("hata durumunda açıklama zorunlu")
        if self.durum == "tamam" and self.hata is not None:
            raise ValueError("başarılı sonuç hata açıklaması taşıyamaz")
        object.__setattr__(self, "veri", MappingProxyType(dict(self.veri)))
