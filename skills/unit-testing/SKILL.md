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


# Tests formels : cinq phases obligatoires (0, puis A à D)
 
## Phase 0 — Extraction et validation des règles de gestion (obligatoire, bloquante)
 
Objectif\u{202f}: fixer une référence **indépendante de l’implémentation** avant d’écrire le moindre oracle. Un test dont l’attendu est copié du code ne détecte aucun défaut de ce code. Aucune assertion, matrice ou modèle n’est écrit tant que `rules.md` n’a pas passé la porte de validation (0.4).
 
### 0.1 Sources, par ordre d’autorité
 
1. Spécification fournie par l’utilisateur\u{202f}: ticket, document, énoncé, commentaires métier, contrat d’API.
2. Textes externes cités (réglementation, norme, barème)\u{202f}: citer la source, ne jamais la reconstituer de mémoire.
3. Intentions portées par le code\u{202f}: noms de constantes, de fonctions et de codes d’erreur, messages d’erreur, types et unions, docstrings.
4. Comportement de l’implémentation\u{202f}: dernier recours. Il sert à repérer des écarts avec les sources 1 à 3 et ne constitue jamais une règle à lui seul.
 
### 0.2 Extraction
 
Produire `rules.md` à côté des matrices du module (`__test-matrices__/unit/<chemin_fichier>/<Classe>/<fonction>/rules.md` ou `__test-matrices__/flows/<feature>/<nom-parcours>/rules.md`), à partir de `templates/rules.md.tpl`. Une ligne par règle\u{202f}:
 
| ID | Catégorie | Énoncé | Bornes exactes | Résultat attendu | Source | Statut |
|---|---|---|---|---|---|---|
 
- Catégories\u{202f}: `VALID` (validation d’entrée), `ELIG` (éligibilité), `CALC` (formule ou calcul), `SEUIL` (seuil de décision), `ETAT` (transition d’état), `EFFET` (appel de dépendance ou effet de bord).
- Une condition atomique par règle. Chaque seuil indique son opérateur (`<`, `<=`, `>`, `>=`) et sa valeur, tirés de la source, jamais lus dans le code.
- Consigner aussi l’ordre observable\u{202f}: première erreur levée quand plusieurs entrées sont invalides, ordre des motifs de rejet, ordre des appels aux dépendances.
- Pour chaque formule, fournir au moins trois valeurs de référence calculées indépendamment du code (calcul manuel, tableur ou autre outil), avec la tolérance d’arrondi.
- Domaine d’entrée\u{202f}: préciser si `NaN`, `Infinity`, les non-entiers, les types erronés et les chaînes vides sont rejetés. Si la source est muette, la règle est `À CONFIRMER`.
 
Statuts\u{202f}:
 
- `VALIDÉE`\u{202f}: source externe au code, ou confirmée par l’utilisateur.
- `À CONFIRMER`\u{202f}: source unique = le code, ou énoncé ambigu.
- `CONTRADICTOIRE`\u{202f}: deux sources incompatibles.
- `HORS PÉRIMÈTRE`\u{202f}: volontairement non testée, avec la raison.
 
### 0.3 Recherche des contradictions et des lacunes
 
Pour chaque règle, confronter le nom, le message, le commentaire, le type et la condition codée. Vérifier au minimum\u{202f}:
 
- nom ou code d’erreur contre condition (un suffixe `_FG` contre un test sur une seule classe)\u{202f};
- message contre opérateur («\u{202f}ne peut pas dépasser N\u{202f}» contre `>=`)\u{202f};
- unités (mois ou années, euros ou centimes)\u{202f};
- borne documentée contre borne codée\u{202f};
- valeurs d’énumération non traitées\u{202f};
- branches mortes ou plancher inatteignable\u{202f}: noter «\u{202f}code mort probable\u{202f}», sans en faire une règle\u{202f};
- seuils «\u{202f}magiques\u{202f}» sans source\u{202f};
- entrées non contraintes alors que le domaine le suggère (`NaN`, `Infinity`, entiers)\u{202f};
- conditions composées (`&&`, `||`)\u{202f}: lister leurs conditions atomiques pour la Phase C (MC/DC).
 
Toute anomalie devient une ligne `CONTRADICTOIRE` ou `À CONFIRMER` qui cite les deux textes en conflit avec leur emplacement (`fichier:ligne`).
 
### 0.4 Porte de validation (arrêt obligatoire)
 
1. Présenter à l’utilisateur un résumé\u{202f}: nombre de règles par statut, puis chaque règle `À CONFIRMER` ou `CONTRADICTOIRE` avec une question fermée (par exemple\u{202f}: «\u{202f}Fin de prêt à exactement 80 ans\u{202f}: acceptée (A) ou refusée (B)\u{202f}?\u{202f}»).
2. S’arrêter et attendre la réponse. Ne pas poursuivre vers la Phase A.
3. Après réponse, passer les règles concernées à `VALIDÉE` en notant la décision et son auteur. Figer `rules.md`\u{202f}: toute modification ultérieure repasse par cette porte.
4. Si l’échange est impossible (exécution non interactive), poursuivre uniquement sur les règles `VALIDÉE`, marquer les autres `NON TESTÉE : règle non validée` dans le rapport final, et n’écrire aucun oracle pour elles.
 
### 0.5 Traçabilité vers les phases suivantes
 
- Phases B et C\u{202f}: paramètres, partitions, bornes et contraintes des modèles dérivent de la colonne «\u{202f}Bornes exactes\u{202f}». Les modèles PICT et ACTS mentionnent les identifiants de règles qu’ils couvrent.
- Phase D\u{202f}: chaque test commence par l’identifiant de la règle vérifiée (`R-017 : …`). Aucun test sans identifiant, aucune règle `VALIDÉE` sans test. Le rapport final contient la matrice de traçabilité règle → tests.
- Un oracle ne peut être modifié après un échec que si la modification cite la règle qui la justifie. Sinon, l’échec est un défaut du code source (protocole d’auto-correction).
- Si le code contredit une règle `VALIDÉE`, corriger le code et relancer, ne jamais ajuster l’attendu.
 
### 0.6 Critères de sortie
 
- `rules.md` existe et aucune règle `CONTRADICTOIRE` n’est ouverte.
- Chaque règle testée est `VALIDÉE`.
- Chaque seuil précise son opérateur et sa valeur.
- Chaque formule possède au moins trois valeurs de référence indépendantes.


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
  2-way pour les autres) lorsque le modèle ACTS le permet. Petite précision : seule la version binaire basic est disponible pour ACTS, ce qui limite certaines combinaisons avancées.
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
2. Si le bug identifier decoule d'un usage exterieur au périmetre, par exemple une nouvelle proprieter introduit dynamiquement avec des valeurs non initialement prevue, analyse de contexte et toujours demander à l'utilisateur ce qu'il faut faire. Toutes modification d'une règles entrennent une récriture du modele et donc une regeneration de la matrice et des tests.
3. Audit de ses propres tests :
	• Si tu viens d'écrire le code source et les tests dans la même session, traite l'implémentation comme suspecte : dérive l'oracle de test uniquement à partir des spécifications, des règles métier et des propriétés mathématiques, jamais en copiant la logique de l'implémentation.
4. Traçabilité des correctifs :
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

## Autres 
- Considere que l'utilisateur connais déjà comment le skill fonctionne et les fichiers qui sont generés. Soit bref dans tes explications et ne generere que les fichiers utiles précités.