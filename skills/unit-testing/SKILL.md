---
name: formal-unit-testing
description: >
  Génère et refactorise des tests unitaires, d'intégration et E2E paramétrés en
  appliquant des méthodes formelles (PICT Pairwise, NIST ACTS IPOG t-way,
  valeurs limites BVA, partitions d'équivalence, MC/DC et tests fondés sur les
  propriétés). À ACTIVER IMPÉRATIVEMENT lorsque l'utilisateur demande d'écrire,
  compléter, générer ou corriger des tests, d'améliorer la couverture de code
  ou le score de mutation, ou de concevoir des jeux de données pour une
  fonction, une API ou un parcours Playwright. NE PAS ACTIVER pour les revues
  d'architecture sans code de test, le seeding de BDD de développement ou la
  configuration CI/CD pure.
---

# Tests formels : quatre phases obligatoires

## Phase A — Reconnaissance automatique de la base de code

Avant toute écriture :

1. Inspecter les manifestes présents (`package.json`, `tsconfig.json`,
   `playwright.config.*`, `pom.xml`, `build.gradle*`, `pyproject.toml`,
   `pytest.ini`, `*.csproj`, `go.mod`, `Cargo.toml`) et la configuration du
   runner pour identifier les commandes réellement disponibles.
2. Lire au moins un test existant. Reproduire sa convention de nommage
   (`*.spec.ts` ou `*.test.ts`), son emplacement (`__tests__/`, co-localisé ou
   `src/test/`), ses imports, helpers et fixtures. Ne pas introduire un runner
   ou une dépendance parallèle.
3. Déterminer le scope :
   - **unit** : une fonction, méthode ou classe isolée ;
   - **flow** : un parcours E2E Playwright, un endpoint API multi-couches, une
     intégration ou une machine à états multi-méthodes.
4. Extraire le contrat, les préconditions, les résultats, erreurs, effets de
   bord et dépendances. Les attentes ne doivent pas être déduites uniquement
   de l'implémentation.

## Phase B — Arbitrage mathématique PICT vs NIST ACTS (IPOG)

Justifier explicitement le choix dans la réponse finale.

- Avec moins de trois paramètres indépendants, ne pas utiliser d'outil
  combinatoire : couvrir les partitions, BVA, MC/DC si applicable, et les
  propriétés utiles.
- Choisir **PICT**, normalement `--strength 2`, pour la logique métier usuelle,
  les parcours Playwright (navigateur × viewport × rôle × état) et les
  contraintes relationnelles riches (`IF ... THEN ... ELSE`, comparaisons,
  `LIKE`). Le préfixe `~` sert à marquer les valeurs invalides.
- Choisir **NIST ACTS / IPOG**, avec une force de 3 ou 4, pour les domaines
  critiques (finance, sécurité, santé, tarification complexe), plus de dix
  paramètres ou une force mixte (3-way pour les paramètres critiques,
  2-way pour les autres) lorsque le modèle ACTS le permet.
- Dès qu'il y a au moins trois paramètres/options combinables, ne jamais
  fabriquer ni réduire manuellement la matrice : adapter un modèle, exécuter
  `skills/unit-testing/scripts/run-combinatorial.py`, puis utiliser chaque
  ligne produite. Les contraintes impossibles doivent être encodées dans le
  modèle, et non filtrées après génération.

## Phase C — Modélisation formelle et stockage Outline

1. Définir les partitions d'équivalence valides et invalides. Pour chaque
   borne numérique, considérer min-1, min, min+1, max-1, max et max+1 lorsque
   ces valeurs existent dans le domaine. Ajouter 0, `null`, les chaînes et
   tableaux vides si le contrat les autorise ou les rejette. Justifier les
   valeurs impossibles.
2. Pour chaque décision composée (`&&`, `||`), fournir des paires MC/DC où
   chaque condition atomique change indépendamment le résultat, les autres
   restant fixes. Documenter les variantes et interactions irréalisables.
   Pairwise ne remplace jamais MC/DC.
3. Dans PICT, préférer les contraintes relationnelles numériques au listage
   exhaustif, par exemple `IF [speed] = "SAME_DAY" THEN [zone] = "DOMESTIC" AND
   [weight] <= 15;`. Préfixer les valeurs hors domaine par `~` (ex. `weight:
   ~0, 1, 5, 50, ~51`).
4. Respecter la convention de stockage :
   - matrice d'au plus 8 cas sans PICT/ACTS : intégrer les cas directement au
     test ;
   - PICT/ACTS utilisé ou plus de 8 cas : enregistrer les modèles et matrices
     sous `__test-matrices__/unit/<chemin_fichier>/<Classe>/<fonction>/` ou
     `__test-matrices__/flows/<feature>/<nom-parcours>/`.
   - Unité et flow ne doivent pas partager un même dossier de matrice.
5. Traiter les lignes `_isInvalid: true` comme des cas négatifs attendus. La
   valeur `~` est un marqueur de domaine : enlever ce préfixe lors de
   l'hydratation vers le type métier et ne jamais confondre le marqueur avec
   la valeur d'entrée. Avec PICT, deux valeurs invalides ne sont généralement
   pas combinées : compléter explicitement les scénarios multi-invalides requis.

## Phase D — Implémentation, exécution et rapport

1. Utiliser toutes les lignes générées, hydratées vers les types réels, et
   définir pour chacune un oracle indépendant du code testé, y compris pour
   les erreurs. Une matrice est un ensemble de données, pas un oracle.
2. Suivre Arrange / Act / Assert, viser un comportement par test, isoler les
   dépendances externes sans masquer le comportement, et utiliser des
   assertions précises et résistantes aux mutations.
3. Compléter les exemples par des propriétés pertinentes et des générateurs
   bornés. Les tests de propriétés ne remplacent ni les exemples ni leurs
   oracles.
4. Exécuter `python3 skills/unit-testing/scripts/test-orchestrator.py --run`
   depuis la racine du dépôt. Vérifier les suites unit et flows, les rapports
   natifs et le JUnit agrégé sous `.test-reports/`. Rapporter les tests
   réellement exécutés, ignorés et échoués, ainsi que tout outil ou accès
   manquant.

## Protocole d'Auto-Correction et Intégrité de l'Oracle (Anti-Biais)

Lorsqu'une anomalie est détectée pendant l'analyse formelle (BVA, invariants, contrats externes) ou lors de l'exécution de test-orchestrator.py --run :
1. Priorité à la correction du code source (Bug-First) :
	• Si un test échoue ou révèle une faille (ex. entrées NaN/Infinity non rejetées, arrondi prématuré faussant un seuil, sortie d'une dépendance externe non validée, erreur de typage), corrige le code source et relance test-orchestrator.py --run.
	• Ne modifie JAMAIS une assertion ou un oracle de test pour le faire passer sur un comportement défectueux du code source.
2. Audit de ses propres tests :
	• Si tu viens d'écrire le code source et les tests dans la même session, traite l'implémentation comme suspecte : dérive l'oracle de test uniquement à partir des spécifications, des règles métier et des propriétés mathématiques, jamais en copiant la logique de l'implémentation.
3. Traçabilité des correctifs :
	• Liste explicitement dans ta réponse finale les bugs ou cas limites découverts dans le code source et corrigés grâce à l'analyse formelle.

## Outils et modèles

- Préparer PICT (C++), et vérifier Java pour ACTS :
  `bash skills/unit-testing/scripts/setup-tools.sh` ou
  `powershell -File skills/unit-testing/scripts/setup-tools.ps1`.
- Générer JSON typé avec détection des valeurs invalides :
  `python3 skills/unit-testing/scripts/run-combinatorial.py --tool pict
  --model <modèle> --strength 2 --format json`.
  Utiliser `--tool acts --strength 3` ou `--strength 4` avec un modèle ACTS
  pour IPOG.
- Modèles : `templates/model.pict`, `templates/model.acts.txt`.
- Tests : `templates/vitest.spec.ts.tpl`, `templates/playwright.spec.ts.tpl`,
  `templates/JUnit5Test.java.tpl`, `templates/pytest_test.py.tpl`.
- L'orchestrateur accepte également `--unit-command "<commande>"` et
  `--flows-command "<commande>"` pour les dépôts dont la découverte automatique
  ne suffit pas. Les arguments sont séparés sans shell. Ne jamais prétendre
  qu'une suite a été exécutée si elle n'a pas été lancée.
