"""Chargement, validation et accès à la configuration du projet."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .isin import isin_valide

TYPES_VALIDES = {"action", "indice", "etf", "devise", "taux"}
TYPES_PRIX = {"action", "indice", "etf"}
TYPES_BCE = {"devise", "taux"}
PLACES_CONNUES = {"XPAR", "XAMS", "XBRU", "XLIS", "XNYS", "XNAS", "XETR", "XMIL"}


class ErreurConfig(Exception):
    """Configuration absente, illisible ou incohérente."""


@dataclass(frozen=True)
class Parametres:
    historique_premier_passage_jours: int = 1825
    historique_court_jours: int = 1460
    reprise_jours: int = 5
    taille_lot: int = 45
    pause_entre_lots_s: float = 0.5
    tentatives: int = 3
    seuil_variation_pct: float = 30.0
    retard_max_jours: int = 3
    prix_fige_jours: int = 3


@dataclass(frozen=True)
class Actif:
    code: str
    nom: str
    type: str
    devise: str
    source: str
    isin: str | None = None
    place: str | None = None
    a_verifier: bool = False


@dataclass
class Config:
    parametres: Parametres
    actifs: list[Actif]
    chemin: Path
    _par_code: dict[str, Actif] = field(default_factory=dict, repr=False)

    def __post_init__(self) -> None:
        self._par_code = {actif.code: actif for actif in self.actifs}

    @property
    def instruments_prix(self) -> list[Actif]:
        return [actif for actif in self.actifs if actif.type in TYPES_PRIX]

    @property
    def series_bce(self) -> list[Actif]:
        return [actif for actif in self.actifs if actif.type in TYPES_BCE]

    @property
    def actions(self) -> list[Actif]:
        return [actif for actif in self.actifs if actif.type == "action"]

    def par_code(self, code: str) -> Actif:
        return self._par_code[code]


def _lire_section(brut: dict, cle: str, type_actif: str, source: str, erreurs: list[str]) -> list[Actif]:
    actifs: list[Actif] = []
    for ligne in brut.get(cle) or []:
        if not isinstance(ligne, dict) or not ligne.get("code") or not ligne.get("nom"):
            erreurs.append(f"{cle} : entrée invalide {ligne!r}")
            continue
        actifs.append(
            Actif(
                code=str(ligne["code"]).strip(),
                nom=str(ligne["nom"]).strip(),
                type=type_actif,
                devise=str(ligne.get("devise", "EUR")).strip().upper(),
                source=source,
                isin=(str(ligne["isin"]).strip() if ligne.get("isin") else None),
                place=(str(ligne["place"]).strip() if ligne.get("place") else None),
                a_verifier=bool(ligne.get("a_verifier", False)),
            )
        )
    return actifs


def charger_config(chemin: str | Path = "config/actifs.yaml") -> Config:
    """Charge le YAML, contrôle les actifs et applique les réglages connus."""
    chemin = Path(chemin)
    if not chemin.exists():
        raise ErreurConfig(f"Configuration introuvable : {chemin}")
    try:
        brut = yaml.safe_load(chemin.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise ErreurConfig(f"YAML invalide : {exc}") from exc
    if not isinstance(brut, dict):
        raise ErreurConfig("La racine du YAML doit être un dictionnaire.")

    erreurs: list[str] = []
    actifs: list[Actif] = []
    actifs += _lire_section(brut, "actions", "action", "yfinance", erreurs)
    actifs += _lire_section(brut, "indices", "indice", "yfinance", erreurs)
    actifs += _lire_section(brut, "etf", "etf", "yfinance", erreurs)
    actifs += _lire_section(brut, "devises", "devise", "bce", erreurs)
    actifs += _lire_section(brut, "taux", "taux", "bce", erreurs)

    codes = [actif.code for actif in actifs]
    doublons = sorted({code for code in codes if codes.count(code) > 1})
    if doublons:
        erreurs.append(f"codes en double : {', '.join(doublons)}")

    isins = [actif.isin for actif in actifs if actif.isin]
    doublons_isin = sorted({isin for isin in isins if isins.count(isin) > 1})
    if doublons_isin:
        erreurs.append(f"ISIN en double : {', '.join(doublons_isin)}")

    for actif in actifs:
        if actif.type not in TYPES_VALIDES:
            erreurs.append(f"{actif.code} : type inconnu {actif.type}")
        if actif.type == "action" and not actif.isin:
            erreurs.append(f"{actif.code} : une action doit avoir un ISIN")
        if actif.type == "action" and actif.isin and len(actif.isin) != 12:
            erreurs.append(f"{actif.code} : ISIN de longueur invalide {actif.isin}")
        if actif.type == "action" and actif.isin and not isin_valide(actif.isin):
            erreurs.append(f"{actif.code} : clé de contrôle ISIN invalide {actif.isin}")
        if actif.type == "action" and not actif.place:
            erreurs.append(f"{actif.code} : une action doit avoir une place")
        if actif.place and actif.place not in PLACES_CONNUES:
            erreurs.append(f"{actif.code} : place inconnue {actif.place}")

    if not actifs:
        erreurs.append("aucun actif dans la configuration")

    parametres_lus = brut.get("parametres") or {}
    if not isinstance(parametres_lus, dict):
        erreurs.append("parametres : dictionnaire attendu")
        parametres_lus = {}
    inconnus = sorted(set(parametres_lus) - set(Parametres.__dataclass_fields__))
    if inconnus:
        erreurs.append(f"parametres inconnus : {', '.join(inconnus)}")

    if erreurs:
        raise ErreurConfig("Configuration invalide :\n  - " + "\n  - ".join(erreurs))

    parametres_bruts = {
        cle: valeur for cle, valeur in parametres_lus.items() if cle in Parametres.__dataclass_fields__
    }
    return Config(parametres=Parametres(**parametres_bruts), actifs=actifs, chemin=chemin)
