"""Collecte des prix et des séries BCE."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import date, timedelta

import pandas as pd

from . import db
from .config import Actif, Config, Parametres
from .sources.base import SourcePrix, SourceSeries


@dataclass
class ResultatPrix:
    demandes: int = 0
    ok: int = 0
    vides: list[str] = field(default_factory=list)
    prix_recus: int = 0
    prix_ecrits: int = 0
    prix_nouveaux: int = 0
    operations_ecrites: int = 0
    erreurs: list[str] = field(default_factory=list)


@dataclass
class ResultatBCE:
    demandes: int = 0
    ok: int = 0
    valeurs_recues: int = 0
    valeurs_ecrites: int = 0
    vides: list[str] = field(default_factory=list)
    erreurs: list[str] = field(default_factory=list)


def fenetre(derniere: date | None, parametres: Parametres, complet: bool, aujourdhui: date) -> tuple[date, date]:
    """Premier passage : N jours d'historique. Sinon : dernière date moins la reprise."""
    if complet or derniere is None:
        debut = aujourdhui - timedelta(days=parametres.historique_premier_passage_jours)
    else:
        debut = derniere - timedelta(days=parametres.reprise_jours)
    return debut, aujourdhui + timedelta(days=1)


def _colonne(donnees: pd.DataFrame, nom: str):
    return donnees[nom].to_numpy() if nom in donnees.columns else None


def _valeur(tableau, position: int):
    """Valeur d'une colonne à une position, ou None si absente ou NaN."""
    if tableau is None:
        return None
    brut = tableau[position]
    if brut is None:
        return None
    try:
        if brut != brut:  # NaN (et NaT)
            return None
    except (TypeError, ValueError):
        return brut
    return brut


def normaliser(code: str, donnees: pd.DataFrame, source: str = "yfinance") -> tuple[list[tuple], list[tuple]]:
    """Transforme un DataFrame Yahoo en lignes de prix et d'opérations.

    Lecture colonne par colonne (`to_numpy`) plutôt que `iterrows` : mesuré ×19
    sur 57 600 lignes (3,6 s -> 0,2 s), soit ~10 s par passage complet.
    """
    prix: list[tuple] = []
    operations: list[tuple] = []
    if donnees is None or donnees.empty or "Close" not in donnees.columns:
        return prix, operations

    clotures = _colonne(donnees, "Close")
    ouvertures = _colonne(donnees, "Open")
    hauts = _colonne(donnees, "High")
    bas = _colonne(donnees, "Low")
    ajustees = _colonne(donnees, "Adj Close")
    volumes = _colonne(donnees, "Volume")
    dividendes = _colonne(donnees, "Dividends")
    divisions = _colonne(donnees, "Stock Splits")
    jours = [getattr(horodatage, "date", lambda: horodatage)() for horodatage in donnees.index]

    for position, jour in enumerate(jours):
        cloture = _valeur(clotures, position)
        if cloture is None:
            continue
        ajustee = _valeur(ajustees, position)
        volume = _valeur(volumes, position)
        prix.append(
            (
                code,
                jour,
                _valeur(ouvertures, position),
                _valeur(hauts, position),
                _valeur(bas, position),
                float(cloture),
                float(ajustee) if ajustee is not None else float(cloture),
                int(volume) if volume is not None else None,
                source,
            )
        )
        dividende = _valeur(dividendes, position)
        if dividende is not None and float(dividende) > 0:
            operations.append((code, jour, "dividende", None, float(dividende)))
        division = _valeur(divisions, position)
        if division is not None and float(division) != 0:
            ratio = float(division)
            operations.append((code, jour, "division" if ratio > 1 else "regroupement", ratio, None))
    return prix, operations


def collecter_prix(
    config: Config,
    conn,
    source: SourcePrix,
    aujourdhui: date,
    complet: bool = False,
    dry_run: bool = False,
    limite: int | None = None,
) -> ResultatPrix:
    parametres = config.parametres
    actifs: list[Actif] = config.instruments_prix[:limite] if limite else config.instruments_prix
    resultat = ResultatPrix(demandes=len(actifs))
    codes = [actif.code for actif in actifs]
    dernieres = db.dernieres_dates(conn, codes) if not dry_run else db.dernieres_dates(conn, codes)

    for debut_lot in range(0, len(actifs), parametres.taille_lot):
        lot = actifs[debut_lot : debut_lot + parametres.taille_lot]
        debuts = [fenetre(dernieres.get(actif.code), parametres, complet, aujourdhui)[0] for actif in lot]
        debut = min(debuts)
        _, fin = fenetre(None, parametres, True, aujourdhui)
        try:
            donnees = source.telecharger([actif.code for actif in lot], debut, fin)
        except Exception as exc:
            resultat.erreurs.append(f"lot {debut_lot // parametres.taille_lot + 1} : {exc}")
            resultat.vides.extend(actif.code for actif in lot)
            continue

        for actif in lot:
            serie = donnees.get(actif.code)
            if serie is None or serie.empty:
                try:
                    serie = source.telecharger([actif.code], debut, fin).get(actif.code)
                except Exception as exc:
                    resultat.erreurs.append(f"{actif.code} : {exc}")
                    serie = None
            if serie is None or serie.empty:
                resultat.vides.append(actif.code)
                continue
            lignes_prix, lignes_operations = normaliser(actif.code, serie)
            if not lignes_prix:
                resultat.vides.append(actif.code)
                continue
            resultat.ok += 1
            resultat.prix_recus += len(lignes_prix)
            precedent = dernieres.get(actif.code)
            resultat.prix_nouveaux += sum(1 for ligne in lignes_prix if precedent is None or ligne[1] > precedent)
            if not dry_run:
                resultat.prix_ecrits += db.upsert_prix(conn, lignes_prix)
                resultat.operations_ecrites += db.upsert_operations(conn, lignes_operations)
        if debut_lot + parametres.taille_lot < len(actifs):
            import time

            time.sleep(parametres.pause_entre_lots_s)
    return resultat


def collecter_bce(
    config: Config,
    conn,
    source: SourceSeries,
    aujourdhui: date,
    dry_run: bool = False,
) -> ResultatBCE:
    parametres = config.parametres
    resultat = ResultatBCE(demandes=len(config.series_bce))
    debut, fin = fenetre(None, parametres, True, aujourdhui)

    def telecharger(actif: Actif) -> tuple[Actif, list[tuple[date, float]] | None, Exception | None]:
        try:
            return actif, source.telecharger(actif.code, debut, fin - timedelta(days=1)), None
        except Exception as exc:  # réseau, série inconnue
            return actif, None, exc

    # Une série BCE prend ~1 s, et onze séries se téléchargent sans risque en parallèle :
    # six requêtes simultanées divisent le temps de la BCE sans déclencher de limitation.
    with ThreadPoolExecutor(max_workers=min(6, len(config.series_bce) or 1)) as groupe:
        reponses = list(groupe.map(telecharger, config.series_bce))

    for actif, valeurs, erreur in reponses:
        if erreur is not None:
            resultat.erreurs.append(f"{actif.code} : {erreur}")
            resultat.vides.append(actif.code)
            continue
        if not valeurs:
            resultat.vides.append(actif.code)
            continue
        resultat.ok += 1
        resultat.valeurs_recues += len(valeurs)
        if not dry_run:
            resultat.valeurs_ecrites += db.upsert_series(conn, [(actif.code, jour, valeur) for jour, valeur in valeurs])
    return resultat
