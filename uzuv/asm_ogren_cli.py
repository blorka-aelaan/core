"""asm_ogren — CLI arayüzü."""

from __future__ import annotations

try:
    from .asm_ogren_learner import (
        _cozum_aciklamasi, build_parser, compare, main,
    )
except ImportError:
    from asm_ogren_learner import (
        _cozum_aciklamasi, build_parser, compare, main,
    )

__all__ = ["build_parser", "compare", "main", "_cozum_aciklamasi"]
