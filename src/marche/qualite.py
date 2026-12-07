"""Contrôle qualité : on signale, on ne corrige jamais automatiquement."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path

import yaml

from . import db
from .config import Config

ORDRE_REGLES = [
    "actif_sans_donnees",
    "cotation_en_retard",
    "historique_court",
    "variation_forte",
    "prix_fige",
]

LIBELLES = {
    "actif_sans_donnees": "Actif sans données",
    "cotation_en_retard": "Cotation en retard",
    "historique_court": "Historique court",
    "variation_forte": "Variation > seuil",
    "prix_fige": "Prix figé",
}


@dataclass(frozen=True)
class Anomalie:
    code: str
    nom: str
    date: date | None
    regle: str
    valeur: str
    message: str
    cause: str | None = None
    classement: str = "à instruire"

    @property
    def libelle(self) -> str:
        return LIBELLES.get(self.regle, self.regle)


def charger_causes(chemin: str | Path = "config/anomalies_connues.yaml") -> dict[str, dict]:
    """Charge les causes documentées ; un fichier absent ne bloque rien."""
    chemin = Path(chemin)
    if not chemin.exists():
        return {}
    contenu = yaml.safe_load(chemin.read_text(encoding="utf-8")) or {}
    return contenu if isinstance(contenu, dict) else {}


def _cause(
    code: str,
    jour: date | None,
    causes: dict[str, dict],
    code_par_defaut: bool = True,
) -> tuple[str | None, str]:
    """Cherche une cause datée (CODE|AAAA-MM-JJ), puis une cause générale."""
    if jour is not None:
        entree = causes.get(f"{code}|{jour.isoformat()}") or {}
        if entree:
            return entree.get("cause"), entree.get("classement", "à instruire")
    if not code_par_defaut:
        return None, "à instruire"
    entree = causes.get(code) or {}
    return entree.get("cause"), entree.get("classement", "à instruire")


def _jours(nombre: int) -> str:
    return f"{nombre} jour" if nombre == 1 else f"{nombre} jours"


def detecter(conn, config: Config, causes: dict[str, dict] | None = None) -> list[Anomalie]:
    """Applique les cinq règles et renvoie les anomalies triées.

    Lecture seule : aucune ligne de prix n'est modifiée.
    """
    causes = causes or {}
    parametres = config.parametres
    statistiques = db.statistiques_prix(conn)
    anomalies: list[Anomalie] = []

    avec_donnees = [ligne for ligne in statistiques if ligne[3] > 0]
    dernier_global = max((ligne[5] for ligne in avec_donnees), default=None)

    for code, nom, _type, nombre, debut, fin in statistiques:
        cause, classement = _cause(code, None, causes)
        if nombre == 0:
            anomalies.append(
                Anomalie(
                    code,
                    nom,
                    None,
                    "actif_sans_donnees",
                    "0 ligne",
                    "Aucune donnée sur la fenêtre demandée.",
                    cause,
                    classement,
                )
            )
            continue
        if dernier_global and fin and (dernier_global - fin).days > parametres.retard_max_jours:
            anomalies.append(
                Anomalie(
                    code,
                    nom,
                    fin,
                    "cotation_en_retard",
                    f"{(dernier_global - fin).days} j",
                    f"Dernière cotation le {fin}, marché au {dernier_global}.",
                    cause,
                    classement,
                )
            )
        if debut is None or fin is None:
            continue
        etendue = (fin - debut).days
        if etendue < parametres.historique_court_jours:
            anomalies.append(
                Anomalie(
                    code,
                    nom,
                    debut,
                    "historique_court",
                    _jours(etendue),
                    f"Du {debut} au {fin} : {_jours(etendue)}, "
                    f"seuil {parametres.historique_court_jours} jours.",
                    cause,
                    classement,
                )
            )

    for code, jour, valeur, veille in db.variations_fortes(conn, parametres.seuil_variation_pct):
        actif = config._par_code.get(code)
        nom = actif.nom if actif else code
        variation = (valeur / veille - 1) * 100
        cause, classement = _cause(code, jour, causes, code_par_defaut=False)
        anomalies.append(
            Anomalie(
                code,
                nom,
                jour,
                "variation_forte",
                f"{variation:+.1f} %",
                f"{veille:.4f} -> {valeur:.4f} sur la clôture ajustée.",
                cause,
                classement,
            )
        )

    for code, jour, jours in db.prix_figes(conn, parametres.prix_fige_jours):
        actif = config._par_code.get(code)
        nom = actif.nom if actif else code
        cause, classement = _cause(code, jour, causes, code_par_defaut=False)
        anomalies.append(
            Anomalie(
                code,
                nom,
                jour,
                "prix_fige",
                _jours(jours),
                "Clôture identique et volume nul : donnée probablement figée.",
                cause,
                classement,
            )
        )

    def cle_tri(anomalie: Anomalie):
        ordre = ORDRE_REGLES.index(anomalie.regle) if anomalie.regle in ORDRE_REGLES else 99
        return ordre, anomalie.code, anomalie.date or date.min

    return sorted(anomalies, key=cle_tri)
