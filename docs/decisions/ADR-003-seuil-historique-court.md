# ADR-003 — Seuil absolu pour l'historique court

**Date** : 07/12/2026 · **Statut** : acceptée.

## Contexte

La règle relative signalait un historique court quand le nombre de séances était inférieur à
50 % de la médiane des actifs. Au 07/12/2026, la médiane vaut 1 280 séances et le seuil 640.
Seul `^SBF120` (1 séance) est signalé ; Exens a exactement 640 séances et passe sous le seuil
à une séance près, tandis que Pluxee (728) et URW (933) ne sont pas signalés. La grille de la
séance 3 cite pourtant ces quatre actifs.

Le seuil relatif dépend de la composition et de la croissance des autres historiques : il peut
changer sans qu'aucune donnée de l'actif concerné ne change.

## Décision

Remplacer la règle par une **étendue calendaire inférieure à 1 460 jours (4 ans)**, réglable par
`parametres.historique_court_jours`. L'étendue se mesure entre la première et la dernière cotation.
Le paramètre correspond à 80 % de l'horizon de 5 ans ; si l'horizon passe à 10 ans pour PTF, il
devra être ajusté en conséquence.

Le réglage `couverture_min_pct` devient inutile et est retiré.

## Alternatives écartées

- **Garder `<` la moitié de la médiane** : un seul actif signalé, frontière instable (Exens à 640).
- **Passer à `<=`** : signalerait Exens uniquement, par égalité fortuite ; Pluxee et URW restent
  absents.
- **Seuil de 1 000 séances** : donne le même résultat aujourd'hui, mais dépend des jours fériés et
  des suspensions.
- **Conserver les deux règles** : double signalement et messages contradictoires.

## Conséquences

- Quatre actifs signalés au 07/12/2026 : `^SBF120` (0 jour), Exens (913), Pluxee (1 040) et URW
  (1 333). Le cinquième historique le plus court est à 1 822 jours : aucun faux positif.
- Le message affiche l'étendue calendaire, plus parlante que le nombre de séances.
- Un titre coté depuis plus de quatre ans mais suspendu longtemps n'est pas signalé par cette
  règle ; les trous de collecte relèvent d'un autre contrôle.
- Le test `test_historique_court_utilise_un_seuil_absolu` vérifie la frontière avec un seuil réduit.
