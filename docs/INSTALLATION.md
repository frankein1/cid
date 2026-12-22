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
```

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

Au 22 décembre 2026 : 568 tests, aucun échec, 3 ignorés, environ 7 minutes.

L'option `--pattern` compte : `pytest` seul, comme dans la CI actuelle, ne lance que les fichiers `test_*.py` et laisse de côté les `tests_*.py`.

## 7. Déployer sur Render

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
| `SECRET_KEY` | Valeur aléatoire, propre à l'instance |
| `DEBUG` | `False` |
| `ALLOWED_HOSTS` | Nom de domaine de l'instance |
| `ADMIN_USERNAME`, `ADMIN_PASSWORD`, `ADMIN_EMAIL` | Compte administrateur. **À toujours définir** : le script contient une valeur de secours publique |
| `CID_DEMO` | `1` sur une démonstration ouverte à tous : affiche sur chaque page un bandeau « données fictives » |
| `DEMO_PASSWORD` | Facultatif : remplace le mot de passe public des comptes de démonstration, à la prochaine réinitialisation du jeu |
| `CID_REMISE_A_ZERO_TOTALE` | `1` autorise la remise à zéro totale par un super-administrateur. **Démonstration seulement** |
| `PYTHON_VERSION` | Version de Python, 3.12 ou plus |

`ADMIN_PASSWORD` ne sert qu'à la création du compte : pour un administrateur qui existe déjà, changer le mot de passe dans l'administration.

## 8. Options

Rien de ce qui suit n'est nécessaire pour essayer CID.

| Fonction | Où lire la suite |
|---|---|
| Nom, logo et code du Département | *Administration → Identité du Département* ; à défaut, variables `CID_DEPARTEMENT_*` |
| Stockage des documents (pCloud) | `SECURITE.md` : sans lui, sur Render, les fichiers déposés disparaissent au redémarrage |
| Chiffrement des documents | `CHIFFREMENT_GED.md` |
| Simulation des droits (OpenFisca) | `SIMULATION_DROITS.md` |
| ProConnect | `PROCONNECT.md` |
| RDV Service Public, rdv-insertion | `RDV_SERVICE_PUBLIC.md`, `RDV_INSERTION.md` |
| Courriels | Variables `EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL`. Sans elles, aucun message ne part |

## 9. Sauvegarder et restaurer la base

```bash
pg_dump -Fc -h SERVEUR -U UTILISATEUR BASE > cid.dump
pg_restore --no-owner -h SERVEUR -U UTILISATEUR -d BASE_VIDE cid.dump
```

Les documents de la GED ne sont pas dans la base : les sauvegarder à part, avec la clé maîtresse si le chiffrement est actif.

## Avant tout usage réel

Cette procédure donne une instance d'essai. Pour de vraies données, voir `../SECURITY.md`, `SECURITE.md` et `RESTE_A_FAIRE.md`.
