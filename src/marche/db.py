"""Accès PostgreSQL. pg8000 est un pilote pur Python, disponible sans DLL native."""

from __future__ import annotations

import re
import ssl
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from typing import Iterable, Iterator, Sequence
from urllib.parse import parse_qs, unquote, urlparse

import pg8000.dbapi

from .config import Actif

LignesPrix = Iterable[
    tuple[str, date, float | None, float | None, float | None, float, float | None, int | None, str]
]
LignesOperation = Iterable[tuple[str, date, str, float | None, float | None]]
LignesSerie = Iterable[tuple[str, date, float]]


def analyser_url(url: str) -> dict:
    """Découpe une URL PostgreSQL en paramètres pour pg8000."""
    parsed = urlparse(url)
    if parsed.scheme not in {"postgres", "postgresql"}:
        raise ValueError("DATABASE_URL doit commencer par postgresql://")
    if not parsed.hostname or not parsed.username:
        raise ValueError("DATABASE_URL doit contenir un utilisateur et un hôte.")
    parametres = {
        "user": unquote(parsed.username),
        "password": unquote(parsed.password or ""),
        "host": parsed.hostname,
        "port": parsed.port or 5432,
        "database": (parsed.path or "/boursia").lstrip("/") or "boursia",
    }
    mode_ssl = parse_qs(parsed.query).get("sslmode")
    if mode_ssl:
        parametres["sslmode"] = mode_ssl[-1]
    return parametres


def _contexte_ssl(mode: str) -> ssl.SSLContext | None:
    """Traduit le `sslmode` PostgreSQL en contexte accepté par pg8000."""
    if mode in {"disable", "allow", "prefer"}:
        return None
    if mode == "require":
        contexte = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        contexte.check_hostname = False
        contexte.verify_mode = ssl.CERT_NONE
        return contexte
    if mode == "verify-ca":
        contexte = ssl.create_default_context()
        contexte.check_hostname = False
        return contexte
    if mode == "verify-full":
        return ssl.create_default_context()
    raise ValueError(f"sslmode inconnu : {mode}")


def _parametres_connexion(url: str) -> dict:
    parametres = analyser_url(url)
    mode_ssl = parametres.pop("sslmode", None)
    if mode_ssl:
        parametres["ssl_context"] = _contexte_ssl(mode_ssl)
    return parametres


def connexion(url: str, database: str | None = None):
    parametres = _parametres_connexion(url)
    if database:
        parametres["database"] = database
    return pg8000.dbapi.connect(**parametres)


@contextmanager
def transaction(url: str) -> Iterator:
    conn = connexion(url)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def decouper_sql(script: str) -> list[str]:
    """Découpe un script SQL simple (sans fonctions dollar-quoted)."""
    sans_commentaires = re.sub(r"--[^\n]*", "", script)
    return [instruction.strip() for instruction in sans_commentaires.split(";") if instruction.strip()]


def initialiser_schema(conn, chemin_sql: str | Path = "sql") -> None:
    """Applique dans l'ordre les scripts SQL du dossier, ou un seul fichier."""
    chemin = Path(chemin_sql)
    if chemin.is_dir():
        fichiers = sorted(chemin.glob("*.sql"))
        if not fichiers:
            raise FileNotFoundError(f"Aucun script SQL dans {chemin}")
    else:
        fichiers = [chemin]
    curseur = conn.cursor()
    for fichier in fichiers:
        for instruction in decouper_sql(fichier.read_text(encoding="utf-8")):
            curseur.execute(instruction)
    conn.commit()


TAILLE_LOT_SQL = 500


def upsert_actifs(conn, actifs: Sequence[Actif]) -> None:
    """Insère ou met à jour le référentiel des actifs."""
    curseur = conn.cursor()
    lignes = [(a.code, a.isin, a.nom, a.type, a.place, a.devise, a.source, a.a_verifier) for a in actifs]
    for lot in _lots(lignes, TAILLE_LOT_SQL):
        valeurs = ", ".join(["(%s, %s, %s, %s, %s, %s, %s, %s)"] * len(lot))
        curseur.execute(
            f"""
            INSERT INTO actifs (code, isin, nom, type, place, devise, source, a_verifier)
            VALUES {valeurs}
            ON CONFLICT (code) DO UPDATE SET
                isin = EXCLUDED.isin,
                nom = EXCLUDED.nom,
                type = EXCLUDED.type,
                place = EXCLUDED.place,
                devise = EXCLUDED.devise,
                source = EXCLUDED.source,
                a_verifier = EXCLUDED.a_verifier
            """,
            [valeur for ligne in lot for valeur in ligne],
        )
    conn.commit()


def _lots(lignes: Iterable[tuple], taille: int) -> Iterator[list[tuple]]:
    """Découpe un itérable en paquets de `taille` lignes."""
    lot: list[tuple] = []
    for ligne in lignes:
        lot.append(tuple(ligne))
        if len(lot) >= taille:
            yield lot
            lot = []
    if lot:
        yield lot


def upsert_prix(conn, lignes: LignesPrix, taille_lot: int = TAILLE_LOT_SQL) -> int:
    """Écrit les prix par paquets de 500 lignes.

    Environ 0,08 ms par ligne, contre 3,9 ms avec `executemany` sur la base de test.
    """
    curseur = conn.cursor()
    total = 0
    for lot in _lots(lignes, taille_lot):
        valeurs = ", ".join(["(%s, %s, %s, %s, %s, %s, %s, %s, %s)"] * len(lot))
        curseur.execute(
            f"""
            INSERT INTO prix (code, date, ouverture, haut, bas, cloture, cloture_ajustee, volume, source)
            VALUES {valeurs}
            ON CONFLICT (code, date) DO UPDATE SET
                ouverture = EXCLUDED.ouverture,
                haut = EXCLUDED.haut,
                bas = EXCLUDED.bas,
                cloture = EXCLUDED.cloture,
                cloture_ajustee = EXCLUDED.cloture_ajustee,
                volume = EXCLUDED.volume,
                source = EXCLUDED.source,
                collecte_le = now()
            WHERE prix.ouverture IS DISTINCT FROM EXCLUDED.ouverture
               OR prix.haut IS DISTINCT FROM EXCLUDED.haut
               OR prix.bas IS DISTINCT FROM EXCLUDED.bas
               OR prix.cloture IS DISTINCT FROM EXCLUDED.cloture
               OR prix.cloture_ajustee IS DISTINCT FROM EXCLUDED.cloture_ajustee
               OR prix.volume IS DISTINCT FROM EXCLUDED.volume
               OR prix.source IS DISTINCT FROM EXCLUDED.source
            RETURNING (xmax = 0)
            """,
            [valeur for ligne in lot for valeur in ligne],
        )
        total += sum(1 for (insere,) in curseur.fetchall() if insere)
    conn.commit()
    return total


def upsert_operations(conn, lignes: LignesOperation) -> int:
    curseur = conn.cursor()
    total = 0
    for lot in _lots(lignes, TAILLE_LOT_SQL):
        valeurs = ", ".join(["(%s, %s, %s, %s, %s)"] * len(lot))
        curseur.execute(
            f"""
            INSERT INTO operations (code, date, type, ratio, montant)
            VALUES {valeurs}
            ON CONFLICT (code, date, type) DO UPDATE SET
                ratio = EXCLUDED.ratio,
                montant = EXCLUDED.montant
            """,
            [valeur for ligne in lot for valeur in ligne],
        )
        total += len(lot)
    conn.commit()
    return total


def upsert_series(conn, lignes: LignesSerie, taille_lot: int = TAILLE_LOT_SQL) -> int:
    """Écrit les séries BCE par paquets de 500 lignes, comme `upsert_prix`."""
    curseur = conn.cursor()
    total = 0
    for lot in _lots(lignes, taille_lot):
        valeurs = ", ".join(["(%s, %s, %s)"] * len(lot))
        curseur.execute(
            f"""
            INSERT INTO series_bce (code, date, valeur)
            VALUES {valeurs}
            ON CONFLICT (code, date) DO UPDATE SET valeur = EXCLUDED.valeur
            """,
            [valeur for ligne in lot for valeur in ligne],
        )
        total += len(lot)
    conn.commit()
    return total


def _placeholders(valeurs: Sequence) -> str:
    return ", ".join(["%s"] * len(valeurs))


def dernieres_dates(conn, codes: Sequence[str]) -> dict[str, date]:
    """Dernière date connue en base pour chaque code demandé."""
    if not codes:
        return {}
    curseur = conn.cursor()
    curseur.execute(
        f"SELECT code, max(date) FROM prix WHERE code IN ({_placeholders(codes)}) GROUP BY code",
        list(codes),
    )
    return {code: jour for code, jour in curseur.fetchall()}


def dernieres_dates_series(conn, codes: Sequence[str]) -> dict[str, date]:
    """Dernière date connue en base pour chaque série BCE demandée."""
    if not codes:
        return {}
    curseur = conn.cursor()
    curseur.execute(
        f"SELECT code, max(date) FROM series_bce WHERE code IN ({_placeholders(codes)}) GROUP BY code",
        list(codes),
    )
    return {code: jour for code, jour in curseur.fetchall()}


def compter(conn, table: str) -> int:
    """Compte les lignes d'une table autorisée."""
    if table not in {"prix", "operations", "series_bce", "actifs"}:
        raise ValueError("Table non autorisée.")
    curseur = conn.cursor()
    curseur.execute(f"SELECT count(*) FROM {table}")
    return int(curseur.fetchone()[0])


def statistiques_prix(conn) -> list[tuple[str, str, str, int, date, date]]:
    curseur = conn.cursor()
    curseur.execute(
        """
        SELECT a.code, a.nom, a.type, count(p.date), min(p.date), max(p.date)
        FROM actifs a
        LEFT JOIN prix p USING (code)
        WHERE a.type IN ('action', 'indice', 'etf')
        GROUP BY a.code, a.nom, a.type
        ORDER BY count(p.date), a.code
        """
    )
    return [(code, nom, type_, int(n), debut, fin) for code, nom, type_, n, debut, fin in curseur.fetchall()]


def variations_fortes(conn, seuil_pct: float) -> list[tuple[str, date, float, float]]:
    curseur = conn.cursor()
    curseur.execute(
        """
        WITH serie AS (
            SELECT code,
                   date,
                   COALESCE(cloture_ajustee, cloture) AS valeur,
                   LAG(COALESCE(cloture_ajustee, cloture)) OVER (PARTITION BY code ORDER BY date) AS veille
            FROM prix
        )
        SELECT code, date, valeur, veille
        FROM serie
        WHERE veille IS NOT NULL AND veille <> 0
          AND abs(valeur / veille - 1) * 100 > %s
        ORDER BY abs(valeur / veille - 1) DESC
        """,
        (seuil_pct,),
    )
    return [(code, jour, float(valeur), float(veille)) for code, jour, valeur, veille in curseur.fetchall()]


def prix_figes(conn, jours: int) -> list[tuple[str, date, int]]:
    """Séries de jours consécutifs à volume nul et clôture identique."""
    curseur = conn.cursor()
    curseur.execute(
        """
        SELECT code, date, cloture, volume
        FROM prix
        WHERE volume = 0
        ORDER BY code, date
        """
    )
    resultats: list[tuple[str, date, int]] = []
    code_courant = None
    suite: list[tuple[date, float]] = []

    def clore() -> None:
        nonlocal suite
        if code_courant and len(suite) >= jours:
            if len({prix for _, prix in suite[-jours:]}) == 1:
                resultats.append((code_courant, suite[-1][0], len(suite)))
        suite = []

    for code, jour, cloture, _volume in curseur.fetchall():
        if code != code_courant:
            clore()
            code_courant = code
        # Même clôture et moins de 4 jours d'écart : on reste dans la même suite
        # (le week-end ne doit pas couper un prix figé).
        if len(suite) == 1 or (suite and suite[-1][1] == float(cloture) and (jour - suite[-1][0]).days <= 4):
            suite.append((jour, float(cloture)))
        else:
            clore()
            suite = [(jour, float(cloture))]
    clore()
    return resultats


def couverture_bce(conn) -> list[tuple[str, int, date | None, date | None]]:
    curseur = conn.cursor()
    curseur.execute(
        """
        SELECT a.code, count(s.date), min(s.date), max(s.date)
        FROM actifs a
        LEFT JOIN series_bce s USING (code)
        WHERE a.type IN ('devise', 'taux')
        GROUP BY a.code
        ORDER BY a.code
        """
    )
    return [(code, int(n), debut, fin) for code, n, debut, fin in curseur.fetchall()]
