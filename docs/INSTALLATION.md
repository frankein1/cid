<!-- docs/INSTALLATION.md -->
# Installer CID

Procédure suivie de bout en bout le 22 décembre 2026, sur une machine vierge : Linux, Python 3.13, PostgreSQL 16. Les données créées sont toutes fictives.

## 1. Prérequis

- **Python 3.12 au minimum** (exigé par Django 6.1) ; la CI utilise la 3.13.
- **PostgreSQL** (la CI utilise la 16). SQLite ne convient pas : CID utilise des fonctions propres à PostgreSQL.
- **git**.

## 2. Récupérer le code

```bash
git clone https://github.com/frankein1/cid.git
cd cid
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
```

La branche par défaut est `render` : c'est la version à jour, celle que Render déploie.

## 3. Créer la base

```bash
sudo -u postgres createuser --createdb --pwprompt cid
sudo -u postgres createdb --owner=cid cid
```

`--createdb` sert aux tests, qui créent leur propre base.

## 4. Écrire le fichier `.env`

À la racine du projet. Ce fichier est ignoré par git : ne jamais le publier.

```ini
SECRET_KEY=une-longue-valeur-aleatoire
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
ALWAYSDATA_NAME=cid
ALWAYSDATA_USER=cid
ALWAYSDATA_PASSWORD=le-mot-de-passe-choisi
ALWAYSDATA_HOST=localhost
ADMIN_USERNAME=admin
ADMIN_PASSWORD=un-mot-de-passe-a-vous
GED_STOCKAGE_TEMPORAIRE=1
```

`GED_STOCKAGE_TEMPORAIRE=1` range les documents dans `/tmp/ged_docs`, pour essayer CID sans installer SeaweedFS. Sans cette ligne et sans SeaweedFS, tout dépôt de document est refusé. **À retirer en production.**

Les variables de base s'appellent `ALWAYSDATA_*` pour des raisons historiques. Elles valent pour n'importe quel serveur PostgreSQL ; le port est toujours 5432.

Pour obtenir une `SECRET_KEY` :

```bash
python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
```

## 5. Installer et lancer

```bash
python manage.py install --no-input   # migrations, profils, MDS fictives, types de documents, administrateur
python manage.py init_demo            # facultatif : familles et comptes fictifs
python manage.py runserver
```

CID répond sur <http://localhost:8000>.

- **Administrateur** : créé par `install`, seulement si `ADMIN_PASSWORD` est défini.
- **Comptes de démonstration** : liste et mot de passe dans `DONNEES_FICTIVES.md`. La variable `DEMO_PASSWORD` permet d'en choisir un autre.

## 6. Lancer les tests

```bash
python manage.py test --pattern="test*.py"
```

Au 2 janvier 2027 : 686 tests, aucun échec, 3 ignorés, environ 5 minutes.

L'option `--pattern` compte : sans elle, Django laisse de côté une partie des fichiers de tests. La CI lance les mêmes tests avec `pytest`, dont les réglages sont dans `pytest.ini`.

## 7. Déployer la démonstration sur Render

Render et pCloud servent à la démonstration, avec des données fictives. Pour de vraies données, voir la partie 8.

| Réglage | Valeur |
|---|---|
| Branche | `render` |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `python render_start.py` |

`render_start.py` applique les migrations, crée les données de base et de démonstration, collecte les fichiers statiques, puis lance gunicorn.

Variables à définir dans *Environment* :

| Variable | Rôle |
|---|---|
| `DATABASE_URL` | Adresse de la base : `postgres://utilisateur:motdepasse@serveur:5432/base` |
| `SECRET_KEY` | Valeur aléatoire, propre à l'instance. Sans elle et avec `DEBUG=False`, CID ne démarre pas |
| `DEBUG` | `False` |
| `ALLOWED_HOSTS` | Nom de domaine de l'instance |
| `ADMIN_USERNAME`, `ADMIN_PASSWORD`, `ADMIN_EMAIL` | Compte administrateur. **À toujours définir** : le script contient une valeur de secours publique |
| `CID_DEMO` | `1` sur une démonstration ouverte à tous : affiche sur chaque page un bandeau « données fictives » |
| `DEMO_PASSWORD` | Facultatif : remplace le mot de passe public des comptes de démonstration, à la prochaine réinitialisation du jeu |
| `CID_REMISE_A_ZERO_TOTALE` | `1` autorise la remise à zéro totale par un super-administrateur. **Démonstration seulement** |
| `PCLOUD_USER`, `PCLOUD_PASSWORD` | Compte pCloud qui garde les documents fictifs de la démonstration. Sans eux, les fichiers déposés disparaissent au redémarrage. Facultatif : `PCLOUD_FOLDER` (`CID_GED` par défaut), `PCLOUD_WEBDAV_URL` |
| `PYTHON_VERSION` | Facultatif : le fichier `.python-version` demande déjà la 3.13 |

`ADMIN_PASSWORD` ne sert qu'à la création du compte : pour un administrateur qui existe déjà, changer le mot de passe dans l'administration.

## 8. Installer sur les serveurs d'une collectivité

Cette partie décrit ce que le code attend. Elle n'a pas encore été suivie en conditions réelles.

**Base de données.** Hors de Render, CID lit les variables `ALWAYSDATA_*` de la partie 4, et non `DATABASE_URL`.

**Démarrage.** Ne pas utiliser `render_start.py` : il crée des données fictives. Lancer `python manage.py install --no-input` et `python manage.py collectstatic --noinput`, puis `gunicorn cid.wsgi:application` derrière un serveur web en HTTPS. `install` crée aussi des MDS d'exemple : les remplacer par les vraies structures, par exemple avec `CLASSEUR_DEPARTEMENT.md`.

**Documents : SeaweedFS.** C'est le stockage de production. Il s'installe à part ([programme et documentation](https://github.com/seaweedfs/seaweedfs)). Pour une seule machine :

```bash
weed server -dir=/srv/seaweedfs -ip=127.0.0.1
```

Variables à définir pour CID :

| Variable | Rôle | Par défaut |
|---|---|---|
| `SEAWEEDFS_MASTER_URL` | Serveur maître, qui attribue un identifiant à chaque fichier | `http://localhost:9333` |
| `SEAWEEDFS_VOLUME_URL` | Serveur de volumes, qui garde les fichiers | `http://localhost:8080` |
| `GED_CLE_MAITRESSE` | Clé de chiffrement des documents (`CHIFFREMENT_GED.md`) | vide : fichiers en clair |

Ne pas définir `PCLOUD_USER` ni `PCLOUD_PASSWORD` : ils feraient passer les documents chez pCloud. Ne pas définir non plus `GED_STOCKAGE_TEMPORAIRE`. Si SeaweedFS ne répond pas, CID refuse le dépôt et prévient l'agent. Lire aussi « Stockage des documents » dans `SECURITE.md`.

**Copie vers un serveur central.** L'architecture prévue : un SeaweedFS dans chaque MDS, et un serveur central (disques en RAID) mis à jour une à deux fois par jour. Cette copie relève de la configuration des serveurs ; CID n'a rien à régler. Sur le serveur central, avec un dossier par MDS :

```bash
# à répéter pour chaque volume de la MDS (1, 2, 3…), par une tâche planifiée
weed backup -master=SERVEUR_MDS:9333 -dir=/srv/central/mds_01 -volumeId=1
```

- La liste des volumes s'obtient avec `echo volume.list | weed shell -master=SERVEUR_MDS:9333`. De nouveaux volumes apparaissent avec le temps : la tâche planifiée doit relire cette liste.
- Un dossier **par MDS** : deux MDS numérotent leurs volumes de la même façon, et leurs fichiers se mélangeraient.
- `weed backup` ne copie que ce qui a changé. Essai réussi en janvier 2027 avec SeaweedFS 4.60, sur une seule machine : les fichiers copiés ont été relus depuis un second serveur.
- Entre deux copies, les documents du jour n'existent que dans la MDS.
- Chaque instance de CID lit une seule adresse : elle ne va pas chercher un document absent sur le serveur central.
- Faire un essai de restauration, avec la clé maîtresse, avant la mise en service.

**Tâche quotidienne.** Planifier `python manage.py entretien_ged` : alertes sur les documents qui expirent sous 30 jours, et fichiers restés à effacer.

**Contrôle.** Déposer un document fictif sur une fiche, redémarrer CID, puis le télécharger.

## 9. Options

Rien de ce qui suit n'est nécessaire pour essayer CID.

| Fonction | Où lire la suite |
|---|---|
| Nom, logo et code du Département | *Administration → Identité du Département* ; à défaut, variables `CID_DEPARTEMENT_*` |
| Structures, services, missions et agents | `CLASSEUR_DEPARTEMENT.md`, `IMPORT_AGENTS.md`, `MISSIONS.md` |
| Stockage des documents | Parties 7 (démonstration) et 8 (production), `SECURITE.md` |
| Chiffrement des documents | `CHIFFREMENT_GED.md` |
| Simulation des droits (OpenFisca) | `SIMULATION_DROITS.md` |
| ProConnect | `PROCONNECT.md` |
| RDV Service Public, rdv-insertion | `RDV_SERVICE_PUBLIC.md`, `RDV_INSERTION.md` |
| Courriels | Variables `EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL`. Sans elles, aucun message ne part |

## 10. Sauvegarder et restaurer la base

```bash
pg_dump -Fc -h SERVEUR -U UTILISATEUR BASE > cid.dump
pg_restore --no-owner -h SERVEUR -U UTILISATEUR -d BASE_VIDE cid.dump
```

Les documents de la GED ne sont pas dans la base : les sauvegarder à part (en production, le dossier de données de SeaweedFS), avec la clé maîtresse si le chiffrement est actif.

## Avant tout usage réel

Les parties 1 à 7 donnent une instance d'essai. Pour de vraies données, voir `../SECURITY.md`, `SECURITE.md` et `RESTE_A_FAIRE.md`.
