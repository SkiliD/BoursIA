"""Les trois contrôles attendus par la séance 3 : actifs, réglages, fenêtre."""

from __future__ import annotations

from datetime import date, timedelta

from marche.collecte import fenetre
from marche.isin import isin_valide

SUFFIXES_PLACES = {".PA": "XPAR", ".AS": "XAMS", ".BR": "XBRU", ".LS": "XLIS"}


def test_liste_des_actifs(config):
    assert len(config.actions) == 120
    codes = [action.code for action in config.actions]
    assert len(codes) == len(set(codes))
    for action in config.actions:
        assert action.isin is not None
        assert len(action.isin) == 12
        assert isin_valide(action.isin), f"ISIN invalide : {action.code} {action.isin}"
        assert action.place in SUFFIXES_PLACES.values(), f"place inconnue : {action.code}"
        assert SUFFIXES_PLACES.get(action.code[-3:]) == action.place, (
            f"code et place incohérents : {action.code} {action.place}"
        )


def test_parametres(config):
    parametres = config.parametres
    assert parametres.historique_premier_passage_jours == 1825
    assert parametres.reprise_jours == 5
    assert parametres.taille_lot == 45
    assert parametres.pause_entre_lots_s == 0.5
    assert parametres.seuil_variation_pct == 30.0
    assert parametres.retard_max_jours == 3
    assert parametres.historique_court_jours == 1460
    assert parametres.prix_fige_jours == 3


def test_fenetre_de_collecte(config):
    parametres = config.parametres
    aujourdhui = date(2026, 12, 7)
    cinq_ans = aujourdhui - timedelta(days=parametres.historique_premier_passage_jours)

    debut, fin = fenetre(None, parametres, complet=True, aujourdhui=aujourdhui)
    assert debut == cinq_ans
    assert fin == aujourdhui + timedelta(days=1)

    debut, _ = fenetre(None, parametres, complet=False, aujourdhui=aujourdhui)
    assert debut == cinq_ans

    debut, fin = fenetre(date(2026, 12, 4), parametres, complet=False, aujourdhui=aujourdhui)
    assert debut == date(2026, 12, 4) - timedelta(days=parametres.reprise_jours)
    assert fin == aujourdhui + timedelta(days=1)
