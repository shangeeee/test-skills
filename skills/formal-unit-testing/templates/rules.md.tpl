# Règles de gestion : <module ou fonction>

Version : <n>   Date : <AAAA-MM-JJ>   Validé par : <nom>

Sources fournies : <spécification, ticket, document, aucune>

## Règles

| ID | Catégorie | Énoncé | Bornes exactes | Résultat attendu | Source | Statut |
|---|---|---|---|---|---|---|
| R-001 | VALID | L’âge du demandeur est compris entre 18 et 75 ans | 18 <= âge <= 75 | sinon erreur `INVALID_AGE` | spécification, § 2 | VALIDÉE |
| R-002 | VALID | Une durée non entière est refusée | durée entière | sinon erreur `INVALID_DURATION` | non précisé | À CONFIRMER |
| R-003 | VALID | Âge en fin de prêt limité à 80 ans | âge + durée/12 > 80 refusé, = 80 accepté | `AGE_MATURITY_EXCEEDED` si > 80 | commentaire « fin de prêt <= 80 ans » | VALIDÉE |
| R-004 | ELIG | Location interdite pour les classes énergie F et G | classe dans {F, G} | motif `ENERGY_BAN_RENTAL_FG` | nom du code d’erreur | À CONFIRMER |
| R-005 | CALC | Mensualité à amortissement constant | voir valeurs de référence | arrondi à 2 décimales (au plus proche) | spécification | VALIDÉE |

## Valeurs de référence indépendantes (formules)

| Règle | Entrées | Résultat attendu | Méthode de calcul |
|---|---|---|---|
| R-005 | <montant, taux, durée> | <valeur> | <tableur, calcul manuel…> |

## Contradictions et lacunes relevées

| Règle | Texte A (emplacement) | Texte B (emplacement) | Question posée | Décision |
|---|---|---|---|---|
| R-004 | nom du motif : `ENERGY_BAN_RENTAL_FG` (fichier:ligne) | condition : classe F seule (fichier:ligne) | Classe G aussi interdite ? | <réponse> |

## Code mort probable

- <élément, emplacement, raison>

## Hors périmètre

- <règle, raison>
