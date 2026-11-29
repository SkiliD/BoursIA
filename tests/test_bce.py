from __future__ import annotations

from datetime import date

import pytest

from marche.sources.bce_source import parse_csv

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
