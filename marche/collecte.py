"""Collecte des prix et des séries BCE."""

from __future__ import annotations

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


def _valeur(ligne, colonne: str):
    valeur = ligne.get(colonne)
    if valeur is None:
        return None
    try:
        if pd.isna(valeur):
            return None
    except (TypeError, ValueError):
        pass
    return valeur


def normaliser(code: str, donnees: pd.DataFrame, source: str = "yfinance") -> tuple[list[tuple], list[tuple]]:
    """Transforme un DataFrame Yahoo en lignes de prix et d'opérations."""
    prix: list[tuple] = []
    operations: list[tuple] = []
    if donnees is None or donnees.empty or "Close" not in donnees.columns:
        return prix, operations

    for horodatage, ligne in donnees.iterrows():
        cloture = _valeur(ligne, "Close")
        if cloture is None:
            continue
        jour = horodatage.date() if hasattr(horodatage, "date") else horodatage
        ajustee = _valeur(ligne, "Adj Close")
        volume = _valeur(ligne, "Volume")
        prix.append(
            (
                code,
                jour,
                _valeur(ligne, "Open"),
                _valeur(ligne, "High"),
                _valeur(ligne, "Low"),
                float(cloture),
                float(ajustee) if ajustee is not None else float(cloture),
                int(volume) if volume is not None else None,
                source,
            )
        )
        dividende = _valeur(ligne, "Dividends")
        if dividende is not None and float(dividende) > 0:
            operations.append((code, jour, "dividende", None, float(dividende)))
        division = _valeur(ligne, "Stock Splits")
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
    for actif in config.series_bce:
        try:
            valeurs = source.telecharger(actif.code, debut, fin - timedelta(days=1))
        except Exception as exc:
            resultat.erreurs.append(f"{actif.code} : {exc}")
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
