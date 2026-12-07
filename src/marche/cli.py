"""Commande `python -m marche`."""

from __future__ import annotations

import argparse
import os
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path

from dotenv import load_dotenv

from . import __version__, db
from .collecte import ResultatBCE, ResultatPrix, collecter_bce, collecter_prix
from .config import ErreurConfig, charger_config
from .qualite import charger_causes, detecter
from .rapport import ajouter_journal, construire_section, prependre_bilan
from .sources.bce_source import BCESource
from .sources.yfinance_source import YFinanceSource

ETAPES = {"prix", "bce", "qualite", "rapport"}


def _arguments(argv: list[str] | None = None) -> argparse.Namespace:
    analyseur = argparse.ArgumentParser(
        prog="python -m marche",
        description="Collecte et contrôle des données de marché BoursIA.",
    )
    analyseur.add_argument("--config", default="config/actifs.yaml", help="chemin du YAML des actifs")
    analyseur.add_argument("--complet", action="store_true", help="premier passage : 5 ans d'historique")
    analyseur.add_argument("--only", default="", help="étapes à exécuter : prix,bce,qualite,rapport")
    analyseur.add_argument("--dry-run", action="store_true", help="aucune écriture en base ni dans les rapports")
    analyseur.add_argument("--limit", type=int, default=None, help="limiter le nombre d'instruments (développement)")
    analyseur.add_argument("--verifier", action="store_true", help="vérifier la configuration, la base et les sources")
    analyseur.add_argument("--version", action="version", version=f"boursia-marche {__version__}")
    return analyseur.parse_args(argv)


def _etapes(brut: str) -> set[str]:
    if not brut:
        return set(ETAPES)
    demandees = {morceau.strip() for morceau in brut.split(",") if morceau.strip()}
    inconnues = demandees - ETAPES
    if inconnues:
        raise ValueError(
            f"Étape inconnue : {', '.join(sorted(inconnues))} (valeurs : prix,bce,qualite,rapport)"
        )
    return demandees


def _verifier(config, url: str) -> int:
    print(
        f"Configuration : {len(config.actifs)} actifs "
        f"({len(config.actions)} actions, {len(config.instruments_prix)} instruments de prix, "
        f"{len(config.series_bce)} séries BCE)"
    )
    try:
        conn = db.connexion(url)
        try:
            # Vérification en lecture seule : aucune création ni mise à jour.
            print(f"Base : OK ({db.compter(conn, 'actifs')} actifs, {db.compter(conn, 'prix')} prix)")
        finally:
            conn.close()
    except Exception as exc:
        print(f"Base : ÉCHEC ({exc})")
        return 1
    aujourdhui = date.today()
    debut = aujourdhui - timedelta(days=30)
    try:
        exemple = config.instruments_prix[0]
        source = YFinanceSource(pause_s=0.5, tentatives=2)
        donnees = source.telecharger([exemple.code], debut, aujourdhui + timedelta(days=1))
        lignes = len(donnees.get(exemple.code, []))
        if not lignes:
            print(f"yfinance : ÉCHEC (aucune ligne pour {exemple.code} sur 30 jours)")
            return 1
        print(f"yfinance : OK ({exemple.code}, {lignes} lignes sur 30 jours)")
    except Exception as exc:
        print(f"yfinance : ÉCHEC ({exc})")
        return 1
    try:
        serie = config.series_bce[0]
        valeurs = BCESource(tentatives=2).telecharger(serie.code, debut, aujourdhui)
        if not valeurs:
            print(f"BCE : ÉCHEC (aucune valeur pour {serie.code} sur 30 jours)")
            return 1
        print(f"BCE : OK ({serie.code}, {len(valeurs)} valeurs sur 30 jours)")
    except Exception as exc:
        print(f"BCE : ÉCHEC ({exc})")
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    arguments = _arguments(argv)
    try:
        config = charger_config(arguments.config)
    except ErreurConfig as exc:
        print(f"Erreur de configuration : {exc}", file=sys.stderr)
        return 2

    url = os.environ.get("DATABASE_URL", "")
    if not url:
        print("DATABASE_URL absente : copier .env.example vers .env et renseigner la connexion.", file=sys.stderr)
        return 2

    if arguments.verifier:
        return _verifier(config, url)

    try:
        etapes = _etapes(arguments.only)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    aujourdhui = date.today()
    debut_passage = datetime.now()
    chrono = time.perf_counter()

    try:
        conn = db.connexion(url)
    except Exception as exc:
        print(f"Connexion PostgreSQL impossible : {exc}", file=sys.stderr)
        return 1

    try:
        if not arguments.dry_run:
            db.initialiser_schema(conn)
            db.upsert_actifs(conn, config.actifs)

        resultat_prix = None
        resultat_bce = None
        if "prix" in etapes:
            mode = "complet" if arguments.complet else "incrémental"
            print(f"Collecte des prix ({len(config.instruments_prix)} instruments, mode {mode})...")
            source = YFinanceSource(
                pause_s=config.parametres.pause_entre_lots_s,
                tentatives=config.parametres.tentatives,
            )
            resultat_prix = collecter_prix(
                config,
                conn,
                source,
                aujourdhui,
                complet=arguments.complet,
                dry_run=arguments.dry_run,
                limite=arguments.limit,
            )
            print(
                f"  {resultat_prix.ok}/{resultat_prix.demandes} actifs, "
                f"{resultat_prix.prix_recus} prix reçus, {resultat_prix.prix_nouveaux} nouveaux"
            )
            if resultat_prix.vides:
                print(f"  sans données : {', '.join(resultat_prix.vides)}")

        if "bce" in etapes:
            print(f"Collecte BCE ({len(config.series_bce)} séries)...")
            resultat_bce = collecter_bce(
                config,
                conn,
                BCESource(tentatives=config.parametres.tentatives),
                aujourdhui,
                dry_run=arguments.dry_run,
            )
            print(f"  {resultat_bce.ok}/{resultat_bce.demandes} séries, {resultat_bce.valeurs_recues} valeurs")

        anomalies = []
        if "qualite" in etapes or "rapport" in etapes:
            anomalies = detecter(conn, config, charger_causes())
            print(f"Qualité : {len(anomalies)} anomalie(s)")

        if resultat_prix is None:
            resultat_prix = ResultatPrix()
        if resultat_bce is None:
            resultat_bce = ResultatBCE()

        duree = time.perf_counter() - chrono
        if "rapport" in etapes and not arguments.dry_run:
            couverture = db.couverture_bce(conn)
            section = construire_section(
                debut_passage,
                duree,
                "complet" if arguments.complet else "incrémental",
                resultat_prix,
                resultat_bce,
                anomalies,
                couverture,
            )
            prependre_bilan("docs/bilan_marche.md", section)
            ajouter_journal(
                "journal/journal_marche.csv",
                {
                    "date_passage": debut_passage.isoformat(timespec="seconds"),
                    "duree_s": f"{duree:.1f}",
                    "mode": "complet" if arguments.complet else "incrémental",
                    "actifs_demandes": resultat_prix.demandes,
                    "actifs_ok": resultat_prix.ok,
                    "prix_recus": resultat_prix.prix_recus,
                    "prix_nouveaux": resultat_prix.prix_nouveaux,
                    "prix_ecrits": resultat_prix.prix_ecrits,
                    "operations_ecrites": resultat_prix.operations_ecrites,
                    "series_bce_ok": resultat_bce.ok,
                    "valeurs_bce": resultat_bce.valeurs_recues,
                    "anomalies": len(anomalies),
                },
            )
            print("Rapports : docs/bilan_marche.md et journal/journal_marche.csv mis à jour.")

        if not arguments.dry_run:
            print(
                f"Base : {db.compter(conn, 'prix')} prix, "
                f"{db.compter(conn, 'operations')} opérations, "
                f"{db.compter(conn, 'series_bce')} valeurs BCE."
            )
        return 1 if (resultat_prix.vides or resultat_bce.vides) else 0
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
