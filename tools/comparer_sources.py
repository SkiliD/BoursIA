"""Étape 9 : comparer yfinance à une source indépendante sur les cas douteux.

La clé Twelve Data se met dans .env (TWELVE_DATA_API_KEY). Sans clé, le script
s'arrête sans inventer de résultat.
"""

from __future__ import annotations

import argparse
import os
from datetime import date, timedelta

import requests
import yfinance as yf
from dotenv import load_dotenv

CAS_DOUTEUX = [
    ("ATOS.PA", date(2024, 11, 12), "Regroupement d'actions mal reporté selon le cadrage"),
    ("STLAP.PA", date(2026, 11, 27), "Cours de Stellantis signalé comme anormal dans le cadrage"),
    ("^SBF120", date(2026, 11, 27), "Indice SBF 120 : un seul jour chez Yahoo"),
]


def valeur_yahoo(code: str, jour: date) -> float | None:
    try:
        historique = yf.Ticker(code).history(start=jour.isoformat(), end=(jour + timedelta(days=1)).isoformat(), auto_adjust=False)
    except Exception:
        return None
    if historique is None or historique.empty:
        return None
    return float(historique["Close"].iloc[-1])


def valeur_twelve(code: str, jour: date, cle: str) -> tuple[float | None, str]:
    symbole = code.replace(".PA", "").replace("^", "")
    try:
        reponse = requests.get(
            "https://api.twelvedata.com/time_series",
            params={
                "symbol": symbole,
                "exchange": "XPAR",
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
    if charge.get("status") == "error":
        return None, charge.get("message", "erreur API")
    valeurs = charge.get("values") or []
    if not valeurs:
        return None, "aucune valeur"
    try:
        return float(valeurs[0]["close"]), "ok"
    except (KeyError, TypeError, ValueError):
        return None, "réponse inattendue"


def main() -> int:
    load_dotenv()
    analyseur = argparse.ArgumentParser(description="Comparer yfinance et Twelve Data sur des cas douteux.")
    analyseur.add_argument("--cas", nargs="*", default=None, help="couples code:AAAA-MM-JJ")
    analyseur.add_argument("--sortie", default="docs/comparaison_sources.md")
    arguments = analyseur.parse_args()

    cle = os.environ.get("TWELVE_DATA_API_KEY", "").strip()
    if not cle:
        print("TWELVE_DATA_API_KEY absente de .env.")
        print("Créer une clé gratuite sur https://twelvedata.com, la placer dans .env, puis relancer.")
        print("Vérifier d'abord que l'offre gratuite couvre Euronext Paris ; sinon essayer Alpha Vantage.")
        return 2

    cas = CAS_DOUTEUX
    if arguments.cas:
        cas = []
        for element in arguments.cas:
            code, jour = element.rsplit(":", 1)
            cas.append((code, date.fromisoformat(jour), "cas fourni en argument"))

    lignes = ["## Comparaison yfinance / Twelve Data", "", "| Actif | Date | yfinance | Twelve Data | Écart | Verdict |", "|---|---|---:|---:|---:|---|"]
    for code, jour, motif in cas:
        yahoo = valeur_yahoo(code, jour)
        twelve, statut = valeur_twelve(code, jour, cle)
        if yahoo is None or twelve is None:
            ecart, verdict = "—", f"indéterminé ({statut})"
        else:
            ecart = f"{(twelve / yahoo - 1) * 100:+.2f} %"
            verdict = "concordant" if abs(twelve / yahoo - 1) < 0.005 else "divergent"
        lignes.append(f"| {code} | {jour} | {yahoo if yahoo is not None else '—'} | {twelve if twelve is not None else '—'} | {ecart} | {verdict} — {motif} |")
        print(f"{code} {jour} : yfinance={yahoo} twelvedata={twelve} ({verdict})")

    from pathlib import Path

    chemin = Path(arguments.sortie)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    print(f"\nÉcrit {chemin}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
