<!-- docs/IMPORT_AGENTS.md -->
# Importer les agents par un fichier CSV

Administration de CID → **Users** (les utilisateurs, rubrique « Core - Fondation du système ») → **Importer des agents (CSV)**. Réservé aux comptes qui peuvent ajouter et modifier des utilisateurs dans l'administration.

## Avant de commencer

Créez d'abord les MDS. Les profils existent déjà (`python manage.py init_profils`, lancé par `install`).

## Le fichier

Séparateur point-virgule, une ligne par agent, 500 au plus à créer ou à compléter par fichier. La page propose un modèle vide et la liste des agents actuels dans le même format.

```
matricule;nom;prenom;courriel;mds;profils;ip;aed
10234;EXEMPLE;Agathe;agathe.exemple@example.com;MDS01|MDS02;MDS_AGENTS_SOCIAUX;1;0
10235;MODELE;Bruno;bruno.modele@example.com;;Service adoption;;
```

| Colonne | Contenu |
|---|---|
| `matricule` | Obligatoire, 15 caractères au plus. Reconnaît l'agent ; devient l'identifiant de connexion d'un compte créé. |
| `nom`, `prenom` | Obligatoires pour un nouvel agent. |
| `courriel` | Propre à chaque agent. Nécessaire pour ProConnect. |
| `mds` | Code(s) de MDS séparés par une barre verticale ; la première est la principale si l'agent n'en a pas encore. Vide pour un service départemental. |
| `service` | Facultatif : code de la direction ou du service (un seul, il remplace le précédent). |
| `profils` | Code(s) ou nom(s) de profils séparés par une barre verticale. |

### Une colonne par mission

`1` si l'agent s'en occupe, `0` sinon, vide pour ne rien changer. Chaque Département, et chaque MDS, s'organise comme il veut : dans une petite MDS tous les agents sociaux évaluent les informations préoccupantes, ailleurs des agents précis suivent les AED.

Les colonnes et leurs droits viennent de `core/missions.py` ; la page d'import en affiche la liste. Une colonne absente du fichier ne change rien.

### Le mot « MDS »

Le titre de la colonne `mds` suit le **Vocabulaire du Département** (`cms`, `eds`…) ; `mds` et `structure` restent toujours acceptés.

## Ce que fait l'import

- CID montre d'abord, ligne par ligne, ce qu'il va créer ou compléter. Rien n'est enregistré avant la confirmation.
- À la moindre erreur, rien n'est enregistré.
- Une case vide ne change rien. L'import **ajoute** des MDS et des profils, il n'en **retire** jamais : cela se fait dans la fiche de l'agent. Seules les missions se retirent par le fichier, avec `0`. Il ne désactive aucun compte.
- Un agent qui revient dans une MDS repart sans ses anciens droits locaux (fonction, gestion des comptes).
- Chacun n'attribue que les profils auxquels il a droit, et ne modifie ni son propre compte, ni un compte de niveau supérieur. Les super-administrateurs ne se gèrent pas par fichier.

## Mots de passe

Un compte créé n'a **pas de mot de passe** : un mot de passe provisoire se devine (initiales et date), il ne doit pas attendre des semaines. Le jour de la remise : **Users** → cocher les agents → action **Réinitialiser le mot de passe**. Avec ProConnect, il n'y a rien à faire : l'agent est retrouvé par son courriel.

Pour décrire d'un coup les structures, les services, les missions et les agents : `docs/CLASSEUR_DEPARTEMENT.md`.

## À régler ensuite, hors du fichier

La fonction dans la MDS (directeur, adjoint…), l'équipe IP et les agents d'un pôle insertion.

Code : `core/agents_import.py`, `core/admin_agents.py`. Tests : `core/tests_agents_import.py`.
