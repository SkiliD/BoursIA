from __future__ import annotations

from datetime import date

from marche import db
from marche.config import Actif

ACTIF = Actif(code="TEST.PA", nom="Test", type="action", devise="EUR", source="yfinance", isin="FR0000120271", place="XPAR")


def _ligne(cloture: float):
    return [("TEST.PA", date(2026, 11, 26), 10.0, 11.0, 9.0, cloture, cloture, 1000, "yfinance")]


def test_deux_passages_ne_creent_pas_de_doublon(conn):
    db.upsert_actifs(conn, [ACTIF])
    db.upsert_prix(conn, _ligne(10.0))
    db.upsert_prix(conn, _ligne(10.0))
    assert db.compter(conn, "prix") == 1


def test_une_valeur_corrigee_remplace_l_ancienne(conn):
    db.upsert_actifs(conn, [ACTIF])
    db.upsert_prix(conn, _ligne(10.0))
    db.upsert_prix(conn, _ligne(12.5))
    curseur = conn.cursor()
    curseur.execute("SELECT cloture FROM prix WHERE code = 'TEST.PA' AND date = %s", (date(2026, 11, 26),))
    assert float(curseur.fetchone()[0]) == 12.5
    assert db.compter(conn, "prix") == 1


def test_dernieres_dates(conn):
    db.upsert_actifs(conn, [ACTIF])
    db.upsert_prix(conn, _ligne(10.0))
    assert db.dernieres_dates(conn, ["TEST.PA"]) == {"TEST.PA": date(2026, 11, 26)}
