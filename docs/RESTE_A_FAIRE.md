<!-- docs/RESTE_A_FAIRE.md -->
# Où en est CID, et ce qui reste à faire

État au 1er janvier 2027 (branche `render`, après la PR 182). À lire en premier pour reprendre le projet.

## Où en est le code

- L'installation à partir de zéro fonctionne (`INSTALLATION.md`).
- 679 tests, aucun échec, 3 ignorés ; la CI les lance tous, sur `render` et sur chaque pull request.
- Aucune migration oubliée.

## 1. À corriger d'abord (petits travaux)

- [ ] **GED : refuser un dépôt quand SeaweedFS ne répond pas.** Aujourd'hui `ged/storage.py` écrit le document dans le stockage temporaire sans prévenir l'agent, et CID ne sait plus le rouvrir ensuite (`SECURITE.md`). À faire avant toute mise en production.
- [ ] **Django** : le réglage `EMAIL_BACKEND` est annoncé comme obsolète, à remplacer par `MAILERS` avant Django 2028.
- [ ] **Style du code** : relevé `ruff` non bloquant dans la CI, code pas encore mis aux normes.

## 2. Modules à terminer

- [ ] **Protection de l'enfance.** Les informations préoccupantes sont codées mais pas prêtes à être présentées ; le registre des mesures (AED, AEMO, placements) est codé (`ENFANCE_MESURES.md`), ainsi que les jeunes majeurs, l'agrément des assistants familiaux, l'adoption et les pupilles (`ENFANCE_DOSSIERS.md`). La loi de décembre 2026 est à activer une fois publiée (`ENFANCE_REGLES.md`). Reste : courriers et pièces, trames, statistiques. Les anciennes ébauches ASE sont dans `protection_enfance/_archives` (non chargées, à garder). Pour une démonstration, masquer l'onglet.
- [ ] **Adoption et pupilles de l'État** : première version codée, à éprouver avec un service adoption (accès aux origines, adoption internationale et délaissement non traités).
- [ ] **Violences faites aux femmes** : prévu, non commencé.
- [ ] **RSA** : suivi des heures d'activité ; statistiques par commune et par âge (`INSERTION.md`).
- [ ] **Relation usager** : l'envoi externe des courriers reste à faire par le service.

## 3. Adapter CID à d'autres Départements

Déjà fait : vocabulaire réglable, identité du Département, règlement FSL paramétrable, moteur commun « plafonds et fréquence » (`core/plafonds.py`) appliqué au FSL et aux aides financières (`AIDES_PLAFONDS.md`), titre du décideur, types de structures, missions confiées agent par agent (`MISSIONS.md`), import des agents (`IMPORT_AGENTS.md`), classeur Excel de toute l'organisation (`CLASSEUR_DEPARTEMENT.md`), noms des services et prestataires locaux (plateforme d'écoute, accueils mère-enfants).

- [ ] **Catalogue d'aides financières réglable** (nom, public, forme), à partir du modèle `TypeAide`. Les plafonds et la fréquence sont déjà réglables. Aujourd'hui, chaque aide est un cas particulier.
- [ ] **Étapes du circuit après décision** activables en administration.
- [ ] **Domicile de secours** : règle nationale, absente du code.

## 4. Échanges avec d'autres services

| Service | État | Ce qui manque |
|---|---|---|
| API Particulier | Testé sur le bac à sable | Une habilitation, demandée par une collectivité |
| ProConnect | Prêt, désactivé | L'inscription par une collectivité |
| RDV Service Public | Prêt, désactivé | Les identifiants de l'ANCT et un essai sur leur démonstration |
| rdv-insertion | Prêt, désactivé, vérifié contre une simulation | Un compte de test |
| Mon Suivi Social | Idée | Un format commun de fiche de liaison entre CCAS et MDS, puis une passerelle |
| Annuaire de la collectivité (Active Directory) | Prévu | Une collectivité utilisatrice |

## 5. Avant tout usage avec de vraies données

- [ ] Une collectivité responsable de traitement, avec l'avis de son DPO.
- [ ] Analyse d'impact (AIPD) des modules sensibles.
- [ ] Audit de sécurité externe : aucun à ce jour.
- [ ] Hébergement adapté : la démonstration tourne sur des offres gratuites (Render, pCloud). En production, les documents vont dans SeaweedFS (`INSTALLATION.md`, partie 8).
- [ ] Chiffrement de la GED activé, clé maîtresse sauvegardée hors de CID.
- [ ] Sauvegardes de la base et des documents, avec un essai de restauration.
- [ ] Tâches planifiées : `rappels_rdv`, `rappels_aides`, `rappels_ip`, `synchro_rdvsp`, `purger_journal` chaque jour ; `importer_data_inclusion` chaque mardi.
- [ ] Ne pas utiliser `render_start.py` tel quel : il crée les données de démonstration.

## Par où reprendre

1. Suivre `INSTALLATION.md` jusqu'aux tests.
2. Lire `PRESENTATION.md`, puis la note du module qui vous intéresse dans `docs/`.
3. Vérifier que la CI est verte avant et après chaque modification.
