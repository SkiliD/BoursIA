"""Échoue si docs/code.md ne décrit pas tout le code public.

Toute modification de src/marche/, tools/ ou tests/ doit donc mettre le document
à jour.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
DOCUMENTATION = RACINE / "docs" / "code.md"


def _documentation() -> str:
    assert DOCUMENTATION.exists(), "docs/code.md est absent"
    return DOCUMENTATION.read_text(encoding="utf-8")


def _modules() -> list[Path]:
    return sorted(RACINE.glob("src/marche/**/*.py")) + sorted(RACINE.glob("tools/*.py"))


def test_le_document_decrit_tout_le_code_public():
    texte = _documentation()
    manquants: list[str] = []

    for chemin in _modules():
        if chemin.name == "__init__.py":
            continue
        if chemin.name not in texte:
            manquants.append(str(chemin.relative_to(RACINE)))
        arbre = ast.parse(chemin.read_text(encoding="utf-8"))
        for noeud in arbre.body:
            if isinstance(noeud, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if not noeud.name.startswith("_") and noeud.name not in texte:
                    manquants.append(f"{chemin.relative_to(RACINE)}::{noeud.name}")

    for chemin in sorted((RACINE / "tests").glob("*.py")):
        if chemin.name not in texte:
            manquants.append(f"tests/{chemin.name}")

    assert not manquants, "docs/code.md doit décrire : " + ", ".join(manquants)


def test_le_document_indique_sa_date_de_mise_a_jour():
    texte = _documentation()
    assert "## Mettre ce document à jour" in texte
    assert re.search(r"Dernière mise à jour\s*:\s*\d{4}-\d{2}-\d{2}", texte)
