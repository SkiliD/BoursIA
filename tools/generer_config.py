"""Génère config/actifs.yaml à partir des ISIN résolus et des listes fixes.

142 actifs = 120 actions + 6 indices + 5 ETF + 4 devises + 7 taux BCE.
"""

from __future__ import annotations

import json
from pathlib import Path

import yaml

RACINE = Path(__file__).resolve().parents[1]
RESOLUS = RACINE / "config" / "actifs_resolus.json"
SORTIE = RACINE / "config" / "actifs.yaml"

INDICES = [
    {"code": "^FCHI", "nom": "CAC 40", "devise": "EUR", "place": "XPAR"},
    {"code": "^SBF120", "nom": "SBF 120", "devise": "EUR", "place": "XPAR"},
    {"code": "^CN20", "nom": "CAC Next 20", "devise": "EUR", "place": "XPAR"},
    {"code": "^STOXX50E", "nom": "EURO STOXX 50", "devise": "EUR", "place": "XPAR"},
    {"code": "^GSPC", "nom": "S&P 500", "devise": "USD", "place": "XNYS"},
    {"code": "^IXIC", "nom": "Nasdaq Composite", "devise": "USD", "place": "XNAS"},
]

# ETF liquides d'Euronext Paris. L'ISIN est fourni par l'émetteur (RÉF) :
# il n'est pas nécessaire à la collecte des prix et n'est donc pas inventé ici.
ETF = [
    {"code": "CW8.PA", "nom": "Amundi MSCI World UCITS ETF Acc", "devise": "EUR", "place": "XPAR"},
    {"code": "PE500.PA", "nom": "Amundi PEA S&P 500 Screened UCITS ETF Acc", "devise": "EUR", "place": "XPAR"},
    {"code": "CAC.PA", "nom": "Amundi CAC 40 UCITS ETF Dist", "devise": "EUR", "place": "XPAR"},
    {"code": "CEU.PA", "nom": "Amundi MSCI Europe ESG Broad Transition UCITS ETF", "devise": "EUR", "place": "XPAR"},
    {"code": "PAEEM.PA", "nom": "Amundi PEA Emergent ESG Transition UCITS ETF", "devise": "EUR", "place": "XPAR"},
]

DEVISES = [
    {"code": "EXR/D.USD.EUR.SP00.A", "nom": "EUR/USD (BCE)", "devise": "USD"},
    {"code": "EXR/D.GBP.EUR.SP00.A", "nom": "EUR/GBP (BCE)", "devise": "GBP"},
    {"code": "EXR/D.CHF.EUR.SP00.A", "nom": "EUR/CHF (BCE)", "devise": "CHF"},
    {"code": "EXR/D.JPY.EUR.SP00.A", "nom": "EUR/JPY (BCE)", "devise": "JPY"},
]

TAUX = [
    {"code": "YC/B.U2.EUR.4F.G_N_A.SV_C_YM.SR_3M", "nom": "Courbe zone euro 3 mois", "devise": "EUR"},
    {"code": "YC/B.U2.EUR.4F.G_N_A.SV_C_YM.SR_1Y", "nom": "Courbe zone euro 1 an", "devise": "EUR"},
    {"code": "YC/B.U2.EUR.4F.G_N_A.SV_C_YM.SR_2Y", "nom": "Courbe zone euro 2 ans", "devise": "EUR"},
    {"code": "YC/B.U2.EUR.4F.G_N_A.SV_C_YM.SR_5Y", "nom": "Courbe zone euro 5 ans", "devise": "EUR"},
    {"code": "YC/B.U2.EUR.4F.G_N_A.SV_C_YM.SR_10Y", "nom": "Courbe zone euro 10 ans", "devise": "EUR"},
    {"code": "YC/B.U2.EUR.4F.G_N_A.SV_C_YM.SR_30Y", "nom": "Courbe zone euro 30 ans", "devise": "EUR"},
    {"code": "EST/B.EU000A2X2A25.WT", "nom": "€STR (taux sans risque)", "devise": "EUR"},
]

PARAMETRES = {
    "historique_premier_passage_jours": 1825,  # 5 ans, règle du cadrage
    "historique_court_jours": 1460,            # 4 ans : seuil absolu d'historique court
    "reprise_jours": 5,                        # dernière date - 5 jours
    "taille_lot": 45,                          # 45 tickers par requête réseau
    "pause_entre_lots_s": 0.5,
    "tentatives": 3,
    "seuil_variation_pct": 30,
    "retard_max_jours": 3,
    "prix_fige_jours": 3,
}


def main() -> int:
    donnees = json.loads(RESOLUS.read_text(encoding="utf-8"))
    actions = []
    problemes = []
    for ligne in donnees["lignes"]:
        if not ligne.get("code"):
            problemes.append(f"{ligne['nom']} ({ligne['isin']}) : {ligne['statut']}")
            continue
        actions.append(
            {
                "code": ligne["code"],
                "isin": ligne["isin"],
                "nom": ligne["nom"].title(),
                "place": ligne["place"],
                "devise": "EUR",
                "a_verifier": ligne["statut"] != "ok",
            }
        )

    config = {
        "parametres": PARAMETRES,
        "actions": sorted(actions, key=lambda a: a["nom"]),
        "indices": INDICES,
        "etf": ETF,
        "devises": DEVISES,
        "taux": TAUX,
    }
    SORTIE.write_text(
        "# Généré par tools/generer_config.py : ne pas éditer à la main sans raison.\n"
        "# Composition Euronext du 27/11/2026 ; 120 actions + 6 indices + 5 ETF + 4 devises + 7 taux = 142.\n"
        + yaml.safe_dump(config, allow_unicode=True, sort_keys=False, width=120),
        encoding="utf-8",
    )
    total = len(actions) + len(INDICES) + len(ETF) + len(DEVISES) + len(TAUX)
    print(
        f"Écrit {SORTIE} : {len(actions)} actions, {len(INDICES)} indices, "
        f"{len(ETF)} ETF, {len(DEVISES)} devises, {len(TAUX)} taux = {total}"
    )
    if problemes:
        print(f"{len(problemes)} action(s) non résolue(s) :")
        for probleme in problemes:
            print("  -", probleme)
    return 0 if total == 142 and not problemes else 1


if __name__ == "__main__":
    raise SystemExit(main())
