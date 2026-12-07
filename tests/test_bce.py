from __future__ import annotations

from datetime import date, timedelta

import pytest

from marche import db
from marche.collecte import collecter_bce
from marche.config import Actif, Config
from marche.sources.bce_source import parse_csv
from marche.sources.fake import FakeSourceSeries

EXTRAIT = """KEY,FREQ,CURRENCY,TIME_PERIOD,OBS_VALUE,OBS_STATUS
EXR.D.USD.EUR.SP00.A,D,USD,2026-11-26,1.0942,A
EXR.D.USD.EUR.SP00.A,D,USD,2026-11-27,1.0957,A
EXR.D.USD.EUR.SP00.A,D,USD,2026-11-28,,A
"""


def test_parse_csv():
    valeurs = parse_csv(EXTRAIT)
    assert valeurs == [(date(2026, 11, 26), 1.0942), (date(2026, 11, 27), 1.0957)]


def test_parse_csv_colonnes_manquantes():
    with pytest.raises(ValueError):
        parse_csv("a,b\n1,2\n")


def test_collecter_bce_reprend_a_la_derniere_date(conn, config):
    aujourdhui = date(2026, 12, 7)
    serie = Actif(code="SERIE", nom="Série", type="devise", devise="EUR", source="bce")
    config_bce = Config(parametres=config.parametres, actifs=[serie], chemin=config.chemin)
    db.upsert_actifs(conn, [serie])
    source = FakeSourceSeries({serie.code: [(aujourdhui, 1.1)]})

    assert collecter_bce(config_bce, conn, source, aujourdhui).ok == 1
    assert source.appels[0][1] == aujourdhui - timedelta(
        days=config.parametres.historique_premier_passage_jours
    )

    assert collecter_bce(config_bce, conn, source, aujourdhui).ok == 1
    assert source.appels[1][1] == aujourdhui - timedelta(days=config.parametres.reprise_jours)
