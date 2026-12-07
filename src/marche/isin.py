"""Contrôle de validité d'un ISIN (clé de Luhn)."""

from __future__ import annotations


def isin_valide(isin: str) -> bool:
    if len(isin) != 12 or not isin[:-1].isalnum():
        return False
    # Les lettres sont remplacées par deux chiffres : A = 10, ..., Z = 35.
    chiffres: list[int] = []
    for caractere in isin:
        if caractere.isdigit():
            chiffres.append(int(caractere))
        else:
            valeur = ord(caractere.upper()) - ord("A") + 10
            chiffres.extend(divmod(valeur, 10))
    # Clé de Luhn : on double un chiffre sur deux en partant de la droite.
    total = 0
    for position, chiffre in enumerate(reversed(chiffres)):
        if position % 2 == 1:
            chiffre *= 2
            if chiffre > 9:
                chiffre -= 9
        total += chiffre
    return total % 10 == 0
