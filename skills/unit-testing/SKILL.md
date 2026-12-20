---
name: unit-testing
description: Concevoir des tests unitaires avec partitions d'équivalence, BVA, MC/DC, génération combinatoire et tests de propriétés.
---

# Tests unitaires fondés sur des méthodes formelles

## Analyse obligatoire

1. Identifie les comportements, les préconditions, les dépendances et les résultats attendus à partir du contrat, et non de l'implémentation seule.
2. Définis les partitions d'équivalence valides et invalides. Pour chaque borne numérique applicable, couvre min-1, min, min+1, max-1, max et max+1 ; adapte ces voisins au domaine et documente les valeurs impossibles.
3. Décompose chaque décision en conditions booléennes. Construis des paires MC/DC démontrant que chaque condition influe indépendamment sur le résultat, en gardant les autres conditions fixes ; documente les cas impossibles et la variante retenue. Le pairwise ne remplace pas MC/DC.
4. Choisis des propriétés et des générateurs pertinents ; vérifie les invariants et les erreurs, y compris les cas limites. Les tests de propriétés complètent les exemples et ne remplacent pas leurs oracles.

## Délégation combinatoire obligatoire

Dès qu'une fonction comporte au moins trois paramètres ou options, ne devine jamais ses combinaisons à la main :

1. Copie `skills/unit-testing/templates/model.pict` ou `model.acts.txt` et adapte les paramètres, partitions et contraintes au contrat. Ne supprime pas après génération les lignes interdites : encode les contraintes dans le modèle.
2. Installe les outils avec `bash skills/unit-testing/scripts/setup-tools.sh` ou `powershell -File skills/unit-testing/scripts/setup-tools.ps1`. ACTS exige Java et éventuellement un téléchargement manuel : suis les instructions du script.
3. Exécute `python3 skills/unit-testing/scripts/run-combinatorial.py --tool pict --model <chemin> --format json > test-matrix.json`. Pour ACTS, remplace `pict` par `acts` et utilise le modèle ACTS. Ajoute `--strength 3` pour les interactions à trois facteurs lorsque nécessaire.
4. Utilise toutes les lignes exactes produites comme données du test paramétré. Transforme explicitement les chaînes en types métier, sans modifier ou filtrer la matrice. Une valeur PICT préfixée par `~` désigne un cas négatif : retire le préfixe lors de la conversion vers l'entrée métier.
5. Définis pour chaque ligne un oracle indépendant du code testé, y compris les erreurs. Les modèles et tests fournis sont des exemples à adapter, pas les spécifications du système.

PICT traite les valeurs négatives spécialement : il ne combine généralement pas deux valeurs négatives dans une même ligne. Ajoute séparément les scénarios invalides multiples nécessaires et documente les interactions inatteignables. Les contraintes peuvent également rendre certaines interactions impossibles.

## Standards

- Respecte strictement Arrange, Act, Assert ; vise un comportement par test.
- Isole les dépendances externes par mocks ou stubs, sans masquer le comportement testé.
- Utilise des assertions précises, résistantes aux mutations, sur les résultats, erreurs et effets pertinents ; évite les assertions tautologiques et les instantanés trop larges.
- Vérifie les frontières, les décisions MC/DC, les combinaisons réalisables et les propriétés ; exécute les tests et indique toute couverture ou installation impossible.
