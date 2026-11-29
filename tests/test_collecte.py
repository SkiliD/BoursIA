from __future__ import annotations

from datetime import date

from marche.collecte import fenetre, normaliser
from marche.config import Parametres
from marche.sources.fake import dataframe_prices


def test_fenetre_complete():
    params = Parametres()
    debut, fin = fenetre(None, params, complet=True, aujourdhui=date(2026, 11, 29))
    assert (date(2026, 11, 29) - debut).days == 1825
    assert fin == date(2026, 11, 30)


def test_fenetre_incrementale_reprend_cinq_jours():
    params = Parametres()
    debut, _ = fenetre(date(2026, 11, 20), params, complet=False, aujourdhui=date(2026, 11, 29))
    assert debut == date(2026, 11, 15)


def test_normaliser_prix_et_operations():
    donnees = dataframe_prices(["2024-05-06", "2024-05-07"], [10.0, 5.0])
    donnees.loc[donnees.index[1], "Stock Splits"] = 2.0
    donnees.loc[donnees.index[1], "Dividends"] = 0.5
    prix, operations = normaliser("TEST.PA", donnees)
    assert len(prix) == 2
    assert prix[0][0] == "TEST.PA"
    assert prix[0][1] == date(2024, 5, 6)
    assert {operation[2] for operation in operations} == {"dividende", "division"}
    division = [operation for operation in operations if operation[2] == "division"][0]
    assert division[3] == 2.0


def test_normaliser_ignore_les_lignes_sans_cloture():
    donnees = dataframe_prices(["2024-05-06"], [10.0])
    donnees.loc[donnees.index[0], "Close"] = None
    prix, operations = normaliser("TEST.PA", donnees)
    assert prix == []
    assert operations == []
