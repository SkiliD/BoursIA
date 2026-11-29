"""Ajustements des prix : divisions, regroupements et dividendes.

Yahoo fournit déjà une clôture ajustée. Ces fonctions servent de contrôle
indépendant et de support aux tests : elles expliquent ce que l'ajustement
doit produire, sans le recalculer pour la base.
"""

from __future__ import annotations

from datetime import date
from typing import Iterable, Sequence


def facteur_division(ratio: float) -> float:
    """Une division 2:1 divise les prix antérieurs par 2."""
    if ratio <= 0:
        raise ValueError("Le ratio d'une division doit être strictement positif.")
    return 1.0 / ratio


def ajuster_division(clotures: Sequence[float], dates: Sequence[date], date_operation: date, ratio: float) -> list[float]:
    """Prix ajustés d'une division : tout ce qui précède la date est divisé."""
    facteur = facteur_division(ratio)
    return [prix * facteur if jour < date_operation else prix for prix, jour in zip(clotures, dates)]


def facteur_dividende(cloture_veille: float, dividende: float) -> float:
    """Facteur de réinvestissement d'un dividende (rendement total)."""
    if cloture_veille <= 0:
        raise ValueError("La clôture de veille doit être strictement positive.")
    return 1.0 - dividende / cloture_veille


def ajuster_dividendes(clotures: Sequence[float], dates: Sequence[date], dividendes: Iterable[tuple[date, float]]) -> list[float]:
    """Ajuste une série de clôtures des dividendes détachés, du plus récent au plus ancien."""
    prix = list(clotures)
    for date_detachement, montant in sorted(dividendes, reverse=True):
        positions = [index for index, jour in enumerate(dates) if jour < date_detachement]
        if not positions:
            continue
        veille = positions[-1]
        if prix[veille] <= 0:
            continue
        facteur = facteur_dividende(prix[veille], montant)
        for index in positions:
            prix[index] *= facteur
    return prix
