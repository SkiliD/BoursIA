"""Étape 9 : comparer yfinance à Twelve Data ou Alpha Vantage sur les cas douteux.

Les clés se mettent dans .env :
- TWELVE_DATA_API_KEY
- ALPHA_VANTAGE_API_KEY

Sans clé, le script s'arrête sans inventer de résultat. Quand une source ne couvre
pas un cas, elle l'indique au lieu de renvoyer une valeur approximative.
"""

from __future__ import annotations

import argparse
import os
from datetime import date, timedelta
from pathlib import Path

import requests
import yfinance as yf
from dotenv import load_dotenv

CAS_DOUTEUX = [
    ("ATO.PA", date(2024, 11, 12), "Regroupement d'actions mal reporté selon le cadrage"),
    ("STLAP.PA", date(2026, 11, 27), "Cours de Stellantis signalé comme anormal dans le cadrage"),
    ("^SBF120", date(2026, 11, 27), "Indice SBF 120 : un seul jour chez Yahoo"),
]

SOURCES = {
    "twelvedata": "Twelve Data",
    "alphavantage": "Alpha Vantage",
}

CLES_ENV = {
    "twelvedata": "TWELVE_DATA_API_KEY",
    "alphavantage": "ALPHA_VANTAGE_API_KEY",
}

PLACES_TWELVE = {
    ".PA": "XPAR",
    ".AS": "XAMS",
    ".BR": "XBRU",
    ".LS": "XLIS",
}

SUFFIXES_ALPHA = {
    ".PA": ".PAR",
    ".AS": ".AMS",
    ".BR": ".BRU",
    ".LS": ".LIS",
}

LIMITES = {
    "twelvedata": (
        "Offre gratuite : 800 crédits par jour et 8 par minute. Euronext Paris (XPAR) "
        "est classé Grow+ ; l'offre gratuite ne le couvre pas de façon garantie."
    ),
    "alphavantage": (
        "Offre gratuite : 25 requêtes par jour. Le quotidien s'arrête aux 100 dernières séances ; "
        "un repli hebdomadaire (non marqué payant) couvre l'historique long. L'historique "
        "quotidien complet (outputsize=full) et les indices sont payants."
    ),
}


def _symbole_twelve(code: str) -> tuple[str, str] | None:
    """Rend le symbole et la place Twelve Data, ou None pour un indice."""
    if code.startswith("^"):
        return None
    for suffixe, place in PLACES_TWELVE.items():
        if code.endswith(suffixe):
            return code[: -len(suffixe)], place
    return None


def _symbole_alpha(code: str) -> str | None:
    """Rend le symbole Alpha Vantage avec son suffixe de place, ou None pour un indice."""
    if code.startswith("^"):
        return None
    for suffixe, suffixe_alpha in SUFFIXES_ALPHA.items():
        if code.endswith(suffixe):
            return code[: -len(suffixe)] + suffixe_alpha
    return None


def valeur_yahoo(code: str, jour: date) -> float | None:
    try:
        historique = yf.Ticker(code).history(
            start=jour.isoformat(),
            end=(jour + timedelta(days=1)).isoformat(),
            auto_adjust=False,
        )
    except Exception:
        return None
    if historique is None or historique.empty:
        return None
    return float(historique["Close"].iloc[-1])


def valeur_twelve(code: str, jour: date, cle: str) -> tuple[float | None, str]:
    symbole = _symbole_twelve(code)
    if symbole is None:
        return None, "indice non couvert par Twelve Data"
    nom, place = symbole
    try:
        reponse = requests.get(
            "https://api.twelvedata.com/time_series",
            params={
                "symbol": nom,
                "exchange": place,
                "interval": "1day",
                "start_date": jour.isoformat(),
                "end_date": jour.isoformat(),
                "apikey": cle,
            },
            timeout=30,
        )
        charge = reponse.json()
    except Exception as exc:
        return None, f"erreur réseau : {exc}"
    if not isinstance(charge, dict):
        return None, "réponse inattendue"
    if charge.get("status") == "error":
        return None, charge.get("message", "erreur API")
    valeurs = charge.get("values") or []
    ligne = next((valeur for valeur in valeurs if valeur.get("datetime") == jour.isoformat()), None)
    if ligne is None:
        return None, "date absente de la réponse"
    try:
        return float(ligne["close"]), "ok"
    except (KeyError, TypeError, ValueError):
        return None, "réponse inattendue"


def _valeur_alpha_hebdomadaire(symbole: str, jour: date, cle: str) -> tuple[float | None, str]:
    """Repli gratuit : clôture de la semaine qui contient le jour demandé."""
    try:
        reponse = requests.get(
            "https://www.alphavantage.co/query",
            params={
                "function": "TIME_SERIES_WEEKLY",
                "symbol": symbole,
                "apikey": cle,
            },
            timeout=30,
        )
        charge = reponse.json()
    except Exception as exc:
        return None, f"date hors des 100 dernières séances ; erreur hebdomadaire : {exc}"
    if not isinstance(charge, dict):
        return None, "date hors des 100 dernières séances ; réponse hebdomadaire inattendue"
    for message in ("Error Message", "Information", "Note"):
        if message in charge:
            return None, f"date hors des 100 dernières séances ; {charge[message]}"
    serie = charge.get("Weekly Time Series") or {}
    for cle_date in sorted(serie):
        try:
            fin_semaine = date.fromisoformat(cle_date)
        except ValueError:
            continue
        if 0 <= (fin_semaine - jour).days <= 7:
            try:
                return float(serie[cle_date]["4. close"]), f"hebdomadaire (semaine du {fin_semaine})"
            except (KeyError, TypeError, ValueError):
                return None, "réponse hebdomadaire inattendue"
    return None, "date absente des 100 dernières séances et de l'hebdomadaire"


def _valeur_yahoo_semaine(code: str, jour: date) -> float | None:
    try:
        historique = yf.Ticker(code).history(
            start=jour.isoformat(),
            end=(jour + timedelta(days=7)).isoformat(),
            auto_adjust=False,
        )
    except Exception:
        return None
    if historique is None or historique.empty:
        return None
    return float(historique["Close"].iloc[-1])


def valeur_alpha(code: str, jour: date, cle: str, complet: bool = False) -> tuple[float | None, str]:
    symbole = _symbole_alpha(code)
    if symbole is None:
        return None, "indice non couvert par Alpha Vantage (offre payante)"
    try:
        reponse = requests.get(
            "https://www.alphavantage.co/query",
            params={
                "function": "TIME_SERIES_DAILY",
                "symbol": symbole,
                "outputsize": "full" if complet else "compact",
                "apikey": cle,
            },
            timeout=30,
        )
        charge = reponse.json()
    except Exception as exc:
        return None, f"erreur réseau : {exc}"
    if not isinstance(charge, dict):
        return None, "réponse inattendue"
    for message in ("Error Message", "Information", "Note"):
        if message in charge:
            return None, str(charge[message])
    serie = charge.get("Time Series (Daily)") or {}
    ligne = serie.get(jour.isoformat())
    if ligne is None:
        if complet:
            return None, "date absente de la réponse"
        return _valeur_alpha_hebdomadaire(symbole, jour, cle)
    try:
        return float(ligne["4. close"]), "ok"
    except (KeyError, TypeError, ValueError):
        return None, "réponse inattendue"


def _choisir_source(demandee: str, cles: dict[str, str]) -> str | None:
    if demandee != "auto":
        return demandee if cles[demandee] else None
    # Alpha Vantage est prioritaire : son offre gratuite couvre les actions récentes,
    # alors que Twelve Data Basic ne garantit pas Euronext Paris.
    for source in ("alphavantage", "twelvedata"):
        if cles[source]:
            return source
    return None


def _afficher_aide_cle(source: str | None) -> None:
    if source is None:
        print("Aucune clé de seconde source trouvée dans .env.")
    else:
        print(f"{CLES_ENV[source]} absente de .env.")
        print(f"Source demandée : {SOURCES[source]}.")
    print("Créer une clé, la placer dans .env, puis relancer. Aucun compte n'est créé par ce script.")
    print("Twelve Data gratuit : Euronext Paris est classé Grow+, donc non garanti.")
    print("Alpha Vantage gratuit : 25 requêtes par jour, quotidien limité à 100 séances.")
    print("Pour Atos (12/11/2024), le cours quotidien exact est payant ; le script tente l'hebdomadaire.")
    print("Voir docs/sources.md, section 4.")


def main() -> int:
    load_dotenv()
    analyseur = argparse.ArgumentParser(
        description="Comparer yfinance et Twelve Data ou Alpha Vantage sur des cas douteux."
    )
    analyseur.add_argument(
        "--source",
        choices=("auto", "twelvedata", "alphavantage"),
        default="auto",
        help="source de secours ; auto choisit Alpha Vantage si les deux clés sont présentes",
    )
    analyseur.add_argument("--cas", nargs="*", default=None, help="couples code:AAAA-MM-JJ")
    analyseur.add_argument(
        "--complet",
        action="store_true",
        help="Alpha Vantage : demander outputsize=full (clé payante)",
    )
    analyseur.add_argument("--sortie", default="docs/comparaison_sources.md")
    arguments = analyseur.parse_args()

    cles = {source: os.environ.get(nom, "").strip() for source, nom in CLES_ENV.items()}
    source = _choisir_source(arguments.source, cles)
    if source is None:
        _afficher_aide_cle(arguments.source if arguments.source != "auto" else None)
        return 2

    cas = CAS_DOUTEUX
    if arguments.cas:
        cas = []
        for element in arguments.cas:
            try:
                code, jour = element.rsplit(":", 1)
                cas.append((code, date.fromisoformat(jour), "cas fourni en argument"))
            except ValueError:
                print(f"Cas invalide : {element}. Format attendu : CODE:AAAA-MM-JJ.")
                return 2

    if arguments.complet and source == "twelvedata":
        print("--complet ne s'applique qu'à Alpha Vantage ; ignoré pour Twelve Data.")

    nom_source = SOURCES[source]
    lignes = [
        f"## Comparaison yfinance / {nom_source}",
        "",
        f"> {LIMITES[source]}",
        "",
        f"| Actif | Date | yfinance | {nom_source} | Écart | Verdict |",
        "|---|---|---:|---:|---:|---|",
    ]
    comparaisons = 0
    for code, jour, motif in cas:
        if source == "twelvedata":
            autre, statut = valeur_twelve(code, jour, cles[source])
        else:
            autre, statut = valeur_alpha(code, jour, cles[source], arguments.complet)

        if statut.startswith("hebdomadaire"):
            yahoo = _valeur_yahoo_semaine(code, jour)
        else:
            yahoo = valeur_yahoo(code, jour)

        if yahoo is None and autre is None:
            ecart, verdict = "—", f"indéterminé ({statut}; yfinance absent)"
        elif yahoo is None:
            ecart, verdict = "—", "indéterminé (yfinance absent)"
        elif autre is None:
            ecart, verdict = "—", f"indéterminé ({statut})"
        else:
            ecart = f"{(autre / yahoo - 1) * 100:+.2f} %"
            verdict = "concordant" if abs(autre / yahoo - 1) < 0.005 else "divergent"
            if statut.startswith("hebdomadaire"):
                verdict += f" ({statut})"
            comparaisons += 1

        valeur_yahoo_affichee = yahoo if yahoo is not None else "—"
        valeur_autre_affichee = autre if autre is not None else "—"
        lignes.append(
            f"| {code} | {jour} | {valeur_yahoo_affichee} | {valeur_autre_affichee} "
            f"| {ecart} | {verdict} — {motif} |"
        )
        print(f"{code} {jour} : yfinance={yahoo} {source}={autre} ({verdict})")

    if arguments.complet and source == "alphavantage":
        lignes += ["", "Historique complet demandé à Alpha Vantage (clé payante)."]
    lignes += [
        "",
        f"{comparaisons} cas comparé(s) sur {len(cas)}. "
        "Un cas non couvert par l'offre gratuite reste indéterminé, sans valeur inventée.",
    ]

    chemin = Path(arguments.sortie)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    print(f"\n{comparaisons} cas comparé(s) sur {len(cas)}. Écrit {chemin}")
    return 0 if comparaisons else 1


if __name__ == "__main__":
    raise SystemExit(main())
