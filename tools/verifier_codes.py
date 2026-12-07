"""Vérifie que chaque instrument de la configuration renvoie des données Yahoo."""

from __future__ import annotations

from datetime import date, timedelta

from marche.config import charger_config
from marche.sources.yfinance_source import YFinanceSource

TAILLE_LOT = 15


def main() -> int:
    config = charger_config()
    source = YFinanceSource(pause_s=1.0, tentatives=2)
    debut = date.today() - timedelta(days=10)
    fin = date.today() + timedelta(days=1)
    vides: list[str] = []
    for position in range(0, len(config.instruments_prix), TAILLE_LOT):
        lot = config.instruments_prix[position : position + TAILLE_LOT]
        try:
            donnees = source.telecharger([actif.code for actif in lot], debut, fin)
        except Exception as exc:
            print(f"lot {position // TAILLE_LOT + 1} : ERREUR {exc}")
            vides.extend(actif.code for actif in lot)
            continue
        for actif in lot:
            serie = donnees.get(actif.code)
            nombre = 0 if serie is None else len(serie)
            if not nombre:
                vides.append(actif.code)
                print(f"  VIDE {actif.code:12s} {actif.nom}")
    print(f"\n{len(config.instruments_prix) - len(vides)}/{len(config.instruments_prix)} instruments avec données")
    if vides:
        print("Sans données :", ", ".join(vides))
    return 0 if not vides else 1


if __name__ == "__main__":
    raise SystemExit(main())
