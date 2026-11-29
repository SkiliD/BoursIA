"""Source yfinance : téléchargement par lots, avec reprise et pause."""

from __future__ import annotations

import time
from datetime import date
from typing import Sequence

import pandas as pd
import yfinance as yf


def extraire_par_code(donnees: pd.DataFrame, codes: Sequence[str]) -> dict[str, pd.DataFrame]:
    """Extrait un DataFrame par ticker, quel que soit le niveau de colonnes rendu par Yahoo."""
    resultat: dict[str, pd.DataFrame] = {}
    if donnees is None or donnees.empty:
        return resultat
    if isinstance(donnees.columns, pd.MultiIndex):
        premiers = set(donnees.columns.get_level_values(0))
        for code in codes:
            if code in premiers:
                resultat[code] = donnees[code].dropna(how="all")
    else:
        if len(codes) == 1:
            resultat[codes[0]] = donnees.dropna(how="all")
    return resultat


class YFinanceSource:
    def __init__(self, pause_s: float = 1.5, tentatives: int = 3) -> None:
        self.pause_s = pause_s
        self.tentatives = tentatives

    def telecharger(self, codes: Sequence[str], debut: date, fin: date) -> dict[str, pd.DataFrame]:
        codes = list(codes)
        if not codes:
            return {}
        derniere_erreur: Exception | None = None
        for tentative in range(1, self.tentatives + 1):
            try:
                donnees = yf.download(
                    codes,
                    start=debut.isoformat(),
                    end=fin.isoformat(),
                    auto_adjust=False,
                    actions=True,
                    group_by="ticker",
                    progress=False,
                    threads=True,
                )
                resultat = extraire_par_code(donnees, codes)
                if resultat:
                    return resultat
                derniere_erreur = RuntimeError("réponse vide")
            except Exception as exc:  # réseau, 429, symbole inconnu
                derniere_erreur = exc
            time.sleep(self.pause_s * tentative)
        if derniere_erreur:
            raise RuntimeError(f"yfinance n'a rien renvoyé pour {codes} : {derniere_erreur}") from derniere_erreur
        return {}
