from __future__ import annotations

from datetime import date

import pytest

from marche.ajustements import ajuster_division, ajuster_dividendes, facteur_dividende, facteur_division


def test_facteur_division():
    assert facteur_division(2) == 0.5
    assert facteur_division(1) == 1.0
    with pytest.raises(ValueError):
        facteur_division(0)


def test_division_2_pour_1():
    dates = [date(2024, 1, 1), date(2024, 1, 2), date(2024, 1, 3)]
    prix = [100.0, 102.0, 51.0]
    ajustes = ajuster_division(prix, dates, date(2024, 1, 3), 2)
    assert ajustes == [50.0, 51.0, 51.0]


def test_dividende_reaffiche_le_rendement_total():
    assert facteur_dividende(100.0, 2.0) == pytest.approx(0.98)
    dates = [date(2024, 1, 1), date(2024, 1, 2), date(2024, 1, 3)]
    prix = [100.0, 98.0, 99.0]
    ajustes = ajuster_dividendes(prix, dates, [(date(2024, 1, 2), 2.0)])
    assert ajustes[0] == pytest.approx(98.0)
    assert ajustes[1] == pytest.approx(98.0)
    assert ajustes[2] == pytest.approx(99.0)
