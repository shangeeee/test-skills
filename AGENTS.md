# Routage automatique : `formal-unit-testing`

Le skill cible est [`skills/unit-testing/SKILL.md`](skills/unit-testing/SKILL.md),
nommé `formal-unit-testing`. Lorsqu'il est activé, afficher exactement
`[Skill activé : formal-unit-testing]` avant de travailler.

## Déclencheurs d'activation

Activer le skill dès qu'au moins un déclencheur s'applique :

1. **Intention explicite** : écrire, compléter, générer, refactoriser ou corriger
   des tests ; améliorer la couverture ou le score de mutation ; ou demande qui
   mentionne test, spec, assert, mock, stub, TDD, pairwise, PICT, ACTS, IPOG,
   BVA, MC/DC ou property-based testing.
2. **Cible modifiée** : création ou modification d'un fichier correspondant à
   `**/*.spec.{ts,js,tsx,jsx}`, `**/*.test.{ts,js,tsx,jsx,go}`,
   `**/src/test/**/*Test.{java,kt}`, `**/tests/**/test_*.py`,
   `**/*_test.py` ou `**/*.Tests/**/*Tests.cs`.
3. **Finalisation métier** : demande de « finaliser » ou « sécuriser » une
   logique métier comportant des conditions multiples (`if`/`else`, `switch`),
   des calculs ou au moins trois paramètres.

## Exclusions

Ne pas activer pour le seeding de bases de données de développement, la
configuration CI/CD pure sans code de test, les tests purement visuels/CSS ou
les questions théoriques sans génération de tests.

## Protocole d'exécution

1. Lire le skill ainsi que les instructions locales applicables et afficher le
   message d'activation.
2. Exécuter la **Phase 0 — Règles de gestion** (extraction, puis validation par l’utilisateur dans `rules.md`), puis intégralement la **Phase A — Reconnaissance**, avant toute écriture de test.
3. Si la cible possède au moins trois paramètres ou options combinables,
   générer la matrice avec `skills/unit-testing/scripts/run-combinatorial.py`.
   Il est interdit d'inventer cette matrice manuellement.
4. Valider systématiquement les tests générés avec
   `skills/unit-testing/scripts/test-orchestrator.py --run`.
