# Cadrage du projet DOCS (BoursIA)

> **Comment utiliser ce cadrage.** Copiez ce fichier dans votre projet sous le nom `CADRAGE.md`.
> Les sections 1 à 6 sont fixées par l'enseignant : pour les modifier, demandez son accord et notez-le dans les décisions.
> Les sections 7 à 9 sont tenues à jour par l'équipe : à chaque décision (section 7), et à la fin de chaque séance (sections 8 et 9).
> Vous pouvez les modifier à la main dans VS Code, ou demander à votre IA de proposer la mise à jour : vous relisez toujours avant de garder.

## 1. Le projet en une phrase

Récupérer les rapports financiers annuels des sociétés du SBF 120, en extraire les chiffres balisés (format ESEF) dans une nomenclature commune, et préparer le texte des rapports pour le RAG.

## 2. Ce que le projet livre

- Un **programme Python documenté**, lancé à la main.
- Dans la **base PostgreSQL de MARCHÉ** (même base, nouvelles tables) : la correspondance ISIN → LEI, le **catalogue des documents** (émetteur, type, exercice, pays de dépôt, liens), les **faits financiers** en format long (société, concept, période, unité, valeur) et le **texte** d'un échantillon de rapports.
- Une **nomenclature commune** : une dizaine d'indicateurs (chiffre d'affaires, résultat net, total de l'actif…) rattachés aux étiquettes IFRS, dans un fichier de configuration.
- Un journal CSV et un bilan lisible à chaque passage.

## 3. Les sources

| Source | Données | Accès |
|---|---|---|
| **Table `actifs` de MARCHÉ** | Les 120 sociétés du SBF 120 et leur ISIN | Votre base |
| **API de la GLEIF** | Le LEI (identifiant d'entité juridique) de chaque société, à partir de son ISIN | Sans clé, officielle |
| **API de filings.xbrl.org** | Les rapports annuels ESEF déposés en Europe, et leurs chiffres balisés au format xBRL-JSON | Sans clé. Tenue par XBRL International. Son `robots.txt` demande 2 secondes entre deux appels |

## 4. Les règles

1. Toujours garder le lien vers le document d'origine.
2. Une seule version par exercice : un même rapport peut être déposé deux fois (en France et ailleurs).
3. Seuls les chiffres du groupe (comptes consolidés, sans ventilation par secteur ou par pays) vont dans la nomenclature commune.
4. Toujours garder la devise de chaque chiffre : toutes les sociétés ne publient pas en euros.
5. Relancer ne crée aucun doublon, et ne retélécharge pas ce qui est déjà en base.
6. Respecter le `robots.txt` et les quotas de chaque source. Aucun paramètre écrit en dur dans le code.

## 5. Hors périmètre

- L'agent documentaire prévu dans la fiche du projet (plus tard).
- La correspondance automatique (ML ou LLM) des étiquettes propres à chaque société.
- Les assemblées générales et les présentations aux investisseurs.

## 6. Critères de réussite

- Chaque société du SBF 120 a ses rapports dans le catalogue, ou une raison écrite dans le bilan (pas de LEI, pas de dépôt…).
- Les indicateurs de la nomenclature commune sont en base pour le dernier exercice de la plupart des sociétés, et vérifiés à la main sur 5 sociétés.
- Relancer ne crée aucun doublon.

## 7. Décisions

À compléter par l'équipe : une ligne par décision, avec sa raison.

| Date | Décision | Raison |
|---|---|---|
| | Les 120 sociétés du SBF 120, lues dans la table `actifs` de MARCHÉ | Demande de l'enseignant |
| | | |

## 8. Ce qui a été fait

À compléter par l'équipe à la fin de chaque séance : ce qui marche, les chiffres obtenus (sociétés avec un LEI, documents, faits financiers, couverture de chaque indicateur) et ce qu'ils vous apprennent.

## 9. Ce qu'il reste à faire

À compléter par l'équipe : en particulier les communiqués de résultats (quelle source, quel accès autorisé ?).
