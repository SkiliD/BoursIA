"""Source BCE (SDW / data-api.ecb.europa.eu), sans clé."""

from __future__ import annotations

import csv
import io
from datetime import date
from typing import Iterable

import requests

BASE = "https://data-api.ecb.europa.eu/service/data/{code}"


def parse_csv(texte: str) -> list[tuple[date, float]]:
    """Extrait (TIME_PERIOD, OBS_VALUE) d'un CSV de la BCE, en ignorant les vides."""
    lecteur = csv.DictReader(io.StringIO(texte))
    if lecteur.fieldnames is None or "TIME_PERIOD" not in lecteur.fieldnames or "OBS_VALUE" not in lecteur.fieldnames:
        raise ValueError("CSV BCE inattendu : colonnes TIME_PERIOD/OBS_VALUE absentes.")
    valeurs: list[tuple[date, float]] = []
    for ligne in lecteur:
        periode = (ligne.get("TIME_PERIOD") or "").strip()
        valeur = (ligne.get("OBS_VALUE") or "").strip()
        if not periode or not valeur:
            continue
        valeurs.append((date.fromisoformat(periode), float(valeur)))
    valeurs.sort()
    return valeurs


class BCESource:
    def __init__(self, timeout_s: int = 60, tentatives: int = 3) -> None:
        self.timeout_s = timeout_s
        self.tentatives = tentatives
        self.session = requests.Session()

    def telecharger(self, code: str, debut: date, fin: date) -> list[tuple[date, float]]:
        derniere_erreur: Exception | None = None
        for _ in range(self.tentatives):
            try:
                reponse = self.session.get(
                    BASE.format(code=code),
                    params={
                        "format": "csvdata",
                        "startPeriod": debut.isoformat(),
                        "endPeriod": fin.isoformat(),
                    },
                    timeout=self.timeout_s,
                )
                reponse.raise_for_status()
                return parse_csv(reponse.text)
            except Exception as exc:
                derniere_erreur = exc
        raise RuntimeError(f"BCE : échec pour {code} ({derniere_erreur})") from derniere_erreur
