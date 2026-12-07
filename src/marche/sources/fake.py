"""Sources factices : les tests ne dépendent jamais d'Internet."""

from __future__ import annotations

from datetime import date
from typing import Sequence

import pandas as pd


class FakeSourcePrix:
    def __init__(self, donnees: dict[str, pd.DataFrame]) -> None:
        self.donnees = donnees
        self.appels: list[tuple[list[str], date, date]] = []

    def telecharger(self, codes: Sequence[str], debut: date, fin: date) -> dict[str, pd.DataFrame]:
        self.appels.append((list(codes), debut, fin))
        return {code: self.donnees[code].copy() for code in codes if code in self.donnees}


class FakeSourceSeries:
    def __init__(self, donnees: dict[str, list[tuple[date, float]]]) -> None:
        self.donnees = donnees
        self.appels: list[tuple[str, date, date]] = []

    def telecharger(self, code: str, debut: date, fin: date) -> list[tuple[date, float]]:
        self.appels.append((code, debut, fin))
        return [(jour, valeur) for jour, valeur in self.donnees.get(code, []) if debut <= jour <= fin]


def dataframe_prices(jours: list[str], clotures: list[float], volume: int = 1000) -> pd.DataFrame:
    """Construit un DataFrame au format Yahoo pour une série simple."""
    index = pd.to_datetime(jours)
    return pd.DataFrame(
        {
            "Open": clotures,
            "High": [prix * 1.01 for prix in clotures],
            "Low": [prix * 0.99 for prix in clotures],
            "Close": clotures,
            "Adj Close": clotures,
            "Volume": [volume] * len(clotures),
            "Dividends": [0.0] * len(clotures),
            "Stock Splits": [0.0] * len(clotures),
        },
        index=index,
    )
