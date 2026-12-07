"""Interfaces minimales des sources : le collecteur ne dépend que d'elles."""

from __future__ import annotations

from datetime import date
from typing import Protocol, Sequence

import pandas as pd


class SourcePrix(Protocol):
    def telecharger(self, codes: Sequence[str], debut: date, fin: date) -> dict[str, pd.DataFrame]:
        """Retourne un DataFrame par code, colonnes Yahoo (Open, Close, Adj Close...)."""


class SourceSeries(Protocol):
    def telecharger(self, code: str, debut: date, fin: date) -> list[tuple[date, float]]:
        """Retourne les couples (date, valeur) d'une série."""
