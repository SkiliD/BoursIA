from __future__ import annotations

from datetime import date

import pandas as pd
import pytest

from marche import cli, db


class _FakeYFinance:
    def __init__(self, *args, **kwargs):
        pass

    def telecharger(self, codes, debut, fin):
        index = pd.DatetimeIndex([pd.Timestamp("2026-12-01")])
        return {code: pd.DataFrame({"Close": [10.0]}, index=index) for code in codes}


class _FakeBCE:
    def __init__(self, *args, **kwargs):
        pass

    def telecharger(self, code, debut, fin):
        return [(date(2026, 12, 1), 1.0)]


def test_verifier_ne_modifie_pas_la_base(config, conn, url_test, monkeypatch):
    monkeypatch.setattr(cli, "YFinanceSource", _FakeYFinance)
    monkeypatch.setattr(cli, "BCESource", _FakeBCE)

    assert cli._verifier(config, url_test) == 0
    assert db.compter(conn, "actifs") == 0
    assert db.compter(conn, "prix") == 0


def test_etape_inconnue_leve_une_erreur():
    with pytest.raises(ValueError, match="Étape inconnue"):
        cli._etapes("prix,inconnue")


def test_main_refuse_une_etape_inconnue(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@localhost:5432/boursia")
    assert cli.main(["--only", "inconnue"]) == 2
