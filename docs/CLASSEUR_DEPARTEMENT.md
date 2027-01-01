<!-- docs/CLASSEUR_DEPARTEMENT.md -->
# Le classeur du Département

Toute l'organisation d'un Département dans un seul fichier Excel, à quatre onglets. Administration de CID → **Classeur du Département (Excel)**, réservé aux super-administrateurs.

1. Télécharger le classeur, prérempli avec ce que CID contient déjà.
2. Le compléter. Chaque titre de colonne porte une note.
3. Le déposer. CID montre ce qui va changer, puis enregistre après confirmation.

| Onglet | Colonnes |
|---|---|
| `structures` | `code`, `nom`, `type`, `rattachement`, `adresse`, `code_postal`, `ville`, `telephone`, `courriel`, `secteur` |
| `services` | `code`, `nom`, `type` (direction ou service), `rattachement`, `courriel`, `telephone` |
| `missions` | `mission`, `libelle`, `active` (1 ou 0) |
| `agents` | celles de `docs/IMPORT_AGENTS.md` : matricule, nom, structure, service, profils, 1 ou 0 par mission |

## Règles

- Une case vide, ou un onglet absent, ne change rien. Le classeur ne supprime rien.
- À la moindre erreur, rien n'est enregistré.
- L'ordre des lignes n'a pas d'importance. Un agent peut citer une structure ou un service créé dans le même classeur.
- 500 agents au plus à créer ou à compléter en une fois sur la page ; les agents inchangés ne comptent pas. Au-delà, plusieurs classeurs, ou la commande sans limite : `python manage.py importer_classeur departement.xlsx --auteur admin --enregistrer`.

## Types de structures et accès

Le `type` n'est qu'un **nom** : « Centre médico-social », « antenne », « pôle »… Il apparaît dans les intitulés (« Directeur du Centre médico-social … ») et dans l'objet des courriels. Son genre est deviné d'après le premier mot ; il se corrige dans Administration → Types de structures.

**Qui voit quoi dépend du `rattachement`**, pas du nom : l'encadrement (CODIR) d'une structure voit les dossiers de celles qui en dépendent (`docs/ORGANISATION_MDS.md`). Un seul niveau de rattachement est possible. Pour détacher une structure, passer par sa fiche.

## Missions

Un Département renomme une mission, ou la désactive : ses droits ne s'appliquent alors plus à personne. Une mission que CID ne connaît pas demande un développement, car il faut des écrans derrière.

## Directions et services

Ils décrivent l'organisation et situent les agents (`service_principal`). Ils n'ouvrent aucun droit : les droits viennent des profils et des missions.

Code : `core/classeur.py`, `core/admin_classeur.py`. Tests : `core/tests_classeur.py`.
