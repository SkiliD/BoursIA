"""Journal des passages (CSV) et bilan lisible (Markdown)."""

from __future__ import annotations

import csv
from collections import Counter
from datetime import date, datetime
from pathlib import Path

from .collecte import ResultatBCE, ResultatPrix
from .qualite import Anomalie

COLONNES_JOURNAL = [
    "date_passage",
    "duree_s",
    "mode",
    "actifs_demandes",
    "actifs_ok",
    "prix_recus",
    "prix_nouveaux",
    "prix_ecrits",
    "operations_ecrites",
    "series_bce_ok",
    "valeurs_bce",
    "anomalies",
    "commentaire",
]

TITRE_BILAN = "# Bilan des passages — MARCHÉ\n\n"


def ajouter_journal(chemin: str | Path, ligne: dict) -> None:
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    nouveau = not chemin.exists()
    with chemin.open("a", encoding="utf-8", newline="") as fichier:
        ecrivain = csv.DictWriter(fichier, fieldnames=COLONNES_JOURNAL)
        if nouveau:
            ecrivain.writeheader()
        ecrivain.writerow({colonne: ligne.get(colonne, "") for colonne in COLONNES_JOURNAL})


def _nombre(valeur: int | float | None) -> str:
    if valeur is None:
        return "—"
    return f"{valeur:,}".replace(",", " ")


def construire_section(
    debut: datetime,
    duree_s: float,
    mode: str,
    prix: ResultatPrix,
    bce: ResultatBCE,
    anomalies: list[Anomalie],
    couverture_bce: list[tuple],
) -> str:
    par_regle = Counter(anomalie.regle for anomalie in anomalies)
    par_classement = Counter(anomalie.classement for anomalie in anomalies)
    lignes = [
        f"## Passage du {debut:%d/%m/%Y %H:%M} — {mode}",
        "",
        f"- Durée : {duree_s:.1f} s",
        f"- Actifs de prix : {prix.ok}/{prix.demandes} avec données",
        (
            f"- Prix reçus : {_nombre(prix.prix_recus)} · "
            f"nouveaux : {_nombre(prix.prix_nouveaux)} · "
            f"écrits : {_nombre(prix.prix_ecrits)}"
        ),
        f"- Opérations sur titres : {_nombre(prix.operations_ecrites)}",
        f"- Séries BCE : {bce.ok}/{bce.demandes} · valeurs reçues : {_nombre(bce.valeurs_recues)}",
        f"- Anomalies : {len(anomalies)}",
    ]
    if prix.vides:
        lignes.append(f"- Actifs sans données : {', '.join(prix.vides)}")
    if prix.erreurs:
        lignes.append(f"- Erreurs de collecte : {' ; '.join(prix.erreurs[:5])}")
    if bce.vides:
        lignes.append(f"- Séries BCE vides : {', '.join(bce.vides)}")

    if anomalies:
        lignes += ["", "### Répartition", "", "| Règle | Nombre |", "|---|---:|"]
        for regle, nombre in sorted(par_regle.items(), key=lambda item: (-item[1], item[0])):
            lignes.append(f"| {regle} | {nombre} |")
        lignes += ["", "| Classement | Nombre |", "|---|---:|"]
        for classement, nombre in sorted(par_classement.items()):
            lignes.append(f"| {classement} | {nombre} |")
        lignes += [
            "",
            "### Anomalies (80 premières)",
            "",
            "| Actif | Date | Règle | Valeur | Cause / classement |",
            "|---|---|---|---|---|",
        ]
        for anomalie in anomalies[:80]:
            cause = f"{anomalie.cause} ({anomalie.classement})" if anomalie.cause else anomalie.classement
            lignes.append(
                f"| {anomalie.code} — {anomalie.nom} | {anomalie.date or '—'} "
                f"| {anomalie.libelle} | {anomalie.valeur} | {cause} |"
            )
        if len(anomalies) > 80:
            lignes.append(f"\n*{len(anomalies) - 80} anomalies supplémentaires dans la base, non listées ici.*")

    if couverture_bce:
        lignes += ["", "### Couverture BCE", "", "| Série | Valeurs | Début | Fin |", "|---|---:|---|---|"]
        for code, nombre, debut_serie, fin_serie in couverture_bce:
            lignes.append(f"| {code} | {nombre} | {debut_serie or '—'} | {fin_serie or '—'} |")

    return "\n".join(lignes) + "\n"


def prependre_bilan(chemin: str | Path, section: str) -> None:
    """Insère une section sous le titre, sans toucher aux passages précédents."""
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    if chemin.exists():
        contenu = chemin.read_text(encoding="utf-8")
    else:
        contenu = TITRE_BILAN
    if contenu.startswith(TITRE_BILAN):
        reste = contenu[len(TITRE_BILAN) :]
        nouveau = TITRE_BILAN + section + "\n" + reste
    else:
        nouveau = TITRE_BILAN + section + "\n" + contenu
    chemin.write_text(nouveau, encoding="utf-8")
