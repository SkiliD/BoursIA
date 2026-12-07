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


def test_upsert_prix_compte_les_nouvelles_lignes(conn):
    db.upsert_actifs(conn, [ACTIF])
    assert db.upsert_prix(conn, _ligne(10.0)) == 1
    assert db.upsert_prix(conn, _ligne(10.0)) == 0


def test_analyser_url_conserve_sslmode():
    parametres = db.analyser_url("postgresql://u:p@localhost:5432/boursia?sslmode=require")
    assert parametres["sslmode"] == "require"


def test_dernieres_dates_series(conn):
    serie = Actif(code="SERIE", nom="Série", type="devise", devise="EUR", source="bce")
    db.upsert_actifs(conn, [serie])
    db.upsert_series(conn, [("SERIE", date(2026, 11, 26), 1.1)])
    assert db.dernieres_dates_series(conn, ["SERIE"]) == {"SERIE": date(2026, 11, 26)}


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


def test_la_base_d_essai_a_la_cle_etrangere_series_bce(conn):
    curseur = conn.cursor()
    curseur.execute(
        "SELECT pg_get_constraintdef(oid) FROM pg_constraint "
        "WHERE conname = 'series_bce_code_fkey'"
    )
    ligne = curseur.fetchone()
    assert ligne is not None, "series_bce_code_fkey absente après initialiser_schema"
    assert "REFERENCES actifs(code)" in ligne[0]
