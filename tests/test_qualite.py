from __future__ import annotations

from dataclasses import replace
from datetime import date, timedelta

from marche import db
from marche.config import Actif, Config
from marche.qualite import detecter

ACTIF_A = Actif(code="A.PA", nom="A", type="action", devise="EUR", source="yfinance", isin="FR0000120271", place="XPAR")
ACTIF_B = Actif(code="B.PA", nom="B", type="action", devise="EUR", source="yfinance", isin="FR0000120404", place="XPAR")
ACTIF_C = Actif(code="C.PA", nom="C", type="action", devise="EUR", source="yfinance", isin="FR0000120073", place="XPAR")


def _jour(index: int) -> date:
    return date(2026, 11, 2) + timedelta(days=index)


def _inserer(conn, code: str, clotures: list[float], volumes: list[int]):
    lignes = [
        (code, _jour(index), cloture, cloture, cloture, cloture, cloture, volume, "yfinance")
        for index, (cloture, volume) in enumerate(zip(clotures, volumes))
    ]
    db.upsert_prix(conn, lignes)


def test_les_cinq_familles_sont_detectees(conn, config):
    db.upsert_actifs(conn, [ACTIF_A, ACTIF_B, ACTIF_C])
    _inserer(conn, "A.PA", [100, 100, 100, 100, 100, 150, 150, 150], [1000] * 8)
    _inserer(conn, "B.PA", [10, 10, 10, 10, 10, 10, 10, 10], [1000, 0, 0, 0, 1000, 1000, 1000, 1000])

    anomalies = detecter(conn, config)
    regles = {anomalie.regle for anomalie in anomalies}
    codes_sans_donnees = {anomalie.code for anomalie in anomalies if anomalie.regle == "actif_sans_donnees"}

    assert "actif_sans_donnees" in regles
    assert "C.PA" in codes_sans_donnees
    assert "variation_forte" in regles
    assert "prix_fige" in regles
    assert any(anomalie.code == "A.PA" and anomalie.regle == "variation_forte" for anomalie in anomalies)


def test_pas_de_faux_positif_sous_le_seuil(conn, config):
    db.upsert_actifs(conn, [ACTIF_A])
    _inserer(conn, "A.PA", [100, 110, 120, 130, 140, 150, 160, 170], [1000] * 8)
    anomalies = detecter(conn, config)
    assert all(anomalie.regle != "variation_forte" for anomalie in anomalies)


def test_la_cause_datee_est_reprise(conn, config):
    db.upsert_actifs(conn, [ACTIF_A])
    _inserer(conn, "A.PA", [100, 100, 100, 100, 100, 150], [1000] * 6)
    anomalies = detecter(conn, config, {"A.PA|2026-11-07": {"cause": "Cas documenté", "classement": "événement réel"}})
    forte = [anomalie for anomalie in anomalies if anomalie.regle == "variation_forte"][0]
    assert forte.cause == "Cas documenté"
    assert forte.classement == "événement réel"


def test_historique_court_utilise_un_seuil_absolu(conn, config):
    db.upsert_actifs(conn, [ACTIF_A, ACTIF_B])
    _inserer(conn, "A.PA", [100] * 5, [1000] * 5)    # 4 jours d'étendue
    _inserer(conn, "B.PA", [100] * 12, [1000] * 12)  # 11 jours d'étendue
    seuil_court = Config(
        parametres=replace(config.parametres, historique_court_jours=10),
        actifs=config.actifs,
        chemin=config.chemin,
    )
    anomalies = detecter(conn, seuil_court)
    codes = {anomalie.code for anomalie in anomalies if anomalie.regle == "historique_court"}
    assert codes == {"A.PA"}


def test_une_cause_generale_n_annote_pas_une_variation(conn, config):
    db.upsert_actifs(conn, [ACTIF_A])
    _inserer(conn, "A.PA", [100, 100, 100, 100, 100, 150], [1000] * 6)
    anomalies = detecter(conn, config, {"A.PA": {"cause": "Historique court", "classement": "historique court"}})
    forte = [anomalie for anomalie in anomalies if anomalie.regle == "variation_forte"][0]
    assert forte.cause is None
    assert forte.classement == "à instruire"
