from __future__ import annotations

import pytest

from marche.config import ErreurConfig, charger_config
from marche.isin import isin_valide


def test_perimetre_complet(config):
    assert len(config.actions) == 120
    assert len([a for a in config.actifs if a.type == "indice"]) == 6
    assert len([a for a in config.actifs if a.type == "etf"]) == 5
    assert len(config.series_bce) == 11
    assert len(config.actifs) == 142


def test_codes_et_isin_uniques(config):
    codes = [actif.code for actif in config.actifs]
    isins = [actif.isin for actif in config.actions]
    assert len(codes) == len(set(codes))
    assert len(isins) == len(set(isins))


def test_isin_des_actions(config):
    for action in config.actions:
        assert action.isin is not None
        assert len(action.isin) == 12
        assert isin_valide(action.isin), f"ISIN invalide : {action.code} {action.isin}"


def test_places_des_actions(config):
    places = {action.place for action in config.actions}
    assert places <= {"XPAR", "XAMS", "XBRU", "XLIS"}
    assert "XPAR" in places


def test_parametres(config):
    parametres = config.parametres
    assert parametres.historique_premier_passage_jours == 1825
    assert parametres.reprise_jours == 5
    assert parametres.taille_lot > 0
    assert 0 < parametres.seuil_variation_pct < 100


def test_un_parametre_inconnu_est_refuse(tmp_path):
    chemin = tmp_path / "actifs.yaml"
    chemin.write_text(
        "parametres:\n  historique_premier_passage_jours: 1825\n  seuil_variation_pourcent: 30\n",
        encoding="utf-8",
    )
    with pytest.raises(ErreurConfig, match="parametres inconnus"):
        charger_config(chemin)


def test_une_action_sans_place_est_refusee(tmp_path):
    chemin = tmp_path / "actifs.yaml"
    chemin.write_text(
        "actions:\n"
        "  - code: A.PA\n"
        "    nom: Action test\n"
        "    isin: FR0000120271\n",
        encoding="utf-8",
    )
    with pytest.raises(ErreurConfig, match="place"):
        charger_config(chemin)
