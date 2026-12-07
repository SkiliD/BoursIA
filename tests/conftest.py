from __future__ import annotations

import os
from urllib.parse import quote

import pytest
from dotenv import load_dotenv

from marche import db
from marche.config import charger_config

load_dotenv()


@pytest.fixture(scope="session")
def config():
    return charger_config("config/actifs.yaml")


@pytest.fixture(scope="session")
def url_test() -> str:
    base = os.environ.get("DATABASE_URL", "")
    if not base:
        pytest.skip("DATABASE_URL absente : tests base ignorés")
    parametres = db.analyser_url(base)
    nom_test = f"{parametres['database']}_test"
    try:
        admin = db.connexion(base, database="postgres")
        admin.autocommit = True
        try:
            admin.cursor().execute(f'CREATE DATABASE "{nom_test}"')
        except Exception:
            pass
        admin.close()
    except Exception as exc:
        pytest.skip(f"PostgreSQL injoignable : {exc}")
    utilisateur = quote(parametres["user"], safe="")
    mot_de_passe_encode = quote(parametres["password"], safe="")
    return (
        f"postgresql://{utilisateur}:{mot_de_passe_encode}"
        f"@{parametres['host']}:{parametres['port']}/{nom_test}"
    )


@pytest.fixture()
def conn(url_test):
    conn = db.connexion(url_test)
    db.initialiser_schema(conn)
    curseur = conn.cursor()
    curseur.execute("TRUNCATE prix, operations, series_bce, actifs RESTART IDENTITY CASCADE")
    conn.commit()
    yield conn
    conn.close()
