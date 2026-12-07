"""Résout les ISIN officiels du SBF 120 en codes yfinance.

Entrée  : config/euronext_sbf120_2026-11-27.json (composition Euronext du 27/11/2026)
Sortie  : config/actifs_resolus.json (code, place, statut, nom Yahoo)
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import yfinance as yf

from marche.isin import isin_valide

RACINE = Path(__file__).resolve().parents[1]
ENTREE = RACINE / "config" / "euronext_sbf120_2026-11-27.json"
SORTIE = RACINE / "config" / "actifs_resolus.json"

SUFFIXES = {"XPAR": ".PA", "XAMS": ".AS", "XBRU": ".BR", "XLIS": ".LS"}
EXCHANGES = {"XPAR": "PAR", "XAMS": "AMS", "XBRU": "BRU", "XLIS": "LIS"}

# Corrections manuelles documentées dans le cadrage : Stellantis est coté à
# Milan chez Yahoo, mais sa place Euronext est Paris (XPAR).
OVERRIDES = {
    "NL00150001Q9": "STLAP.PA",
}


def choisir(quotes: list[dict], place: str) -> tuple[dict | None, str]:
    """Retient la cotation de la place Euronext, sinon celle de la même bourse."""
    suffixe = SUFFIXES.get(place, "")
    actions = [q for q in quotes if (q.get("quoteType") or "").upper() == "EQUITY"]
    sur_place = [q for q in actions if str(q.get("symbol", "")).endswith(suffixe)]
    if sur_place:
        return sur_place[0], "ok"
    meme_bourse = [q for q in actions if q.get("exchange") == EXCHANGES.get(place)]
    if meme_bourse:
        return meme_bourse[0], "ok"
    if actions:
        return actions[0], "place_a_verifier"
    return None, "echec"


def resoudre(isin: str, place: str) -> dict:
    if isin in OVERRIDES:
        code = OVERRIDES[isin]
        return {"code": code, "exchange": EXCHANGES.get(place), "nom_yahoo": "correction manuelle", "statut": "ok"}
    derniere_erreur = ""
    for tentative in range(3):
        try:
            quotes = yf.Search(isin, max_results=10).quotes
            quote, statut = choisir(quotes, place)
            if quote is None:
                return {"code": None, "exchange": None, "nom_yahoo": None, "statut": statut, "erreur": "aucune action"}
            return {
                "code": quote.get("symbol"),
                "exchange": quote.get("exchange"),
                "nom_yahoo": quote.get("shortname") or quote.get("longname"),
                "statut": statut,
            }
        except Exception as exc:  # réseau ou limitation Yahoo
            derniere_erreur = f"{type(exc).__name__}: {exc}"
            time.sleep(1.5 * (tentative + 1))
    return {"code": None, "exchange": None, "nom_yahoo": None, "statut": "echec", "erreur": derniere_erreur}


def main() -> int:
    donnees = json.loads(ENTREE.read_text(encoding="utf-8"))
    resultats = []
    for index, ligne in enumerate(donnees["rows"], start=1):
        isin = ligne["isin"]
        if not isin_valide(isin):
            resultats.append({**ligne, "code": None, "statut": "isin_invalide"})
            print(f"[{index:3d}/120] {ligne['nom']:28s} ISIN INVALIDE {isin}", flush=True)
            continue
        resolution = resoudre(isin, ligne["place"])
        resultats.append({**ligne, **resolution})
        marque = "OK " if resolution["statut"] == "ok" else "!! "
        print(
            f"[{index:3d}/120] {marque}{ligne['nom']:28s} {isin} -> "
            f"{resolution['code']} ({resolution['statut']})",
            flush=True,
        )
        time.sleep(0.35)

    SORTIE.write_text(
        json.dumps(
            {
                "source": donnees["source"],
                "date": donnees["date"],
                "lignes": resultats,
            },
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf-8",
    )
    ok = sum(1 for r in resultats if r["statut"] == "ok")
    verifier = sum(1 for r in resultats if r["statut"] == "place_a_verifier")
    echecs = [r for r in resultats if r["statut"] not in {"ok", "place_a_verifier"}]
    print(f"\nRésumé : {ok} OK, {verifier} place à vérifier, {len(echecs)} échecs -> {SORTIE}")
    for echec in echecs:
        print(f"  ECHEC {echec['nom']} {echec['isin']} : {echec.get('erreur', echec['statut'])}")
    return 0 if not echecs else 1


if __name__ == "__main__":
    raise SystemExit(main())
