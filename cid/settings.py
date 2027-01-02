# =============================================================================
# CID - Application web de gestion des dossiers sociaux numériques
# Copyright (c) 2026 Frederic Cotta & Eric Janoyer
# assistance technique : IA
# SPDX-License-identifier : AGPL-3.0-or-later
# ce programme est un logiciel libre tel que défini dans la licence AGPL et distribué dans l'espoir
# qu'il sera utile, mais sans aucune garantie. Il vous appartient donc de souscrire, si vous le souhaitez,
# un contrat de maintenance (auprès du prestataire de votre choix) afin d'en garantir l'installation
# et la disponibilité.
# =============================================================================

"""
cid/settings.py - VERSION RENDER
Optimisé pour Render.com avec PostgreSQL Alwaysdata
"""
from pathlib import Path
import os
import sys
from django.db.backends.signals import connection_created

from dotenv import load_dotenv
load_dotenv()
print("✅ .env chargé :", os.getenv('ALWAYSDATA_NAME'))

# ============================================================
# CRÉATION AUTOMATIQUE DU SCHÉMA PUBLIC
# ============================================================
_schema_verifie = False


def create_schema_if_needed(sender, connection, **kwargs):
    """
    Une seule fois par processus (et non à chaque connexion) : deux connexions simultanées
    (workers gunicorn, requêtes parallèles) faisaient échouer GRANT / ALTER avec
    « tuple concurrently updated », d'où des erreurs 500 aléatoires. Une erreur ici ne bloque plus rien.
    L'utilisateur et la base sont ceux de la configuration (ils étaient écrits en dur auparavant).
    """
    global _schema_verifie
    if _schema_verifie:
        return
    _schema_verifie = True
    from psycopg import sql
    utilisateur = connection.settings_dict.get("USER") or "cid"
    base = connection.settings_dict.get("NAME") or "cid"
    for requete in (sql.SQL("CREATE SCHEMA IF NOT EXISTS public"),
                    sql.SQL("GRANT ALL ON SCHEMA public TO {}").format(sql.Identifier(utilisateur)),
                    sql.SQL("ALTER USER {} SET search_path TO public").format(sql.Identifier(utilisateur)),
                    sql.SQL("ALTER DATABASE {} SET search_path TO public").format(sql.Identifier(base))):
        try:
            with connection.cursor() as cursor:
                cursor.execute(requete.as_string(connection.connection))
        except Exception as e:  # droits insuffisants, accès concurrent… : sans conséquence pour l'application
            print(f"⚠️  Préparation du schéma ignorée ({e.__class__.__name__}) : {e}")

connection_created.connect(create_schema_if_needed)

# ============================================================
# BASE DIR
# ============================================================
BASE_DIR = Path(__file__).resolve().parent.parent

# ============================================================
# FONCTION UNIQUE POUR LES VARIABLES D'ENVIRONNEMENT
# ============================================================
def get_env(key, default=None):
    value = os.environ.get(key)
    if value is not None:
        return value
    try:
        from dotenv import load_dotenv
        load_dotenv()
        return os.environ.get(key, default)
    except:
        return default

# ============================================================
# SÉCURITÉ
# ============================================================
SECRET_KEY = get_env('SECRET_KEY', 'django-insecure-change-me-now-12345')
DEBUG = get_env('DEBUG', 'True').lower() == 'true'
ALLOWED_HOSTS = get_env('ALLOWED_HOSTS', '.onrender.com,localhost,127.0.0.1').split(',')

# Clé de secours réservée à la démonstration (DEBUG) : toute instance hors DEBUG
# refuse de démarrer avec la clé publique du dépôt, qui ne protège rien
# (sessions, CSRF, réinitialisation de mot de passe signées avec une clé connue de tous).
if not DEBUG and SECRET_KEY.startswith('django-insecure'):
    raise RuntimeError(
        "SECRET_KEY n'est pas définie : la clé de secours du dépôt est réservée à la "
        "démonstration (DEBUG=True). Définir SECRET_KEY dans l'environnement du serveur."
    )

# ============================================================
# BASE DE DONNÉES
# ============================================================
if 'RENDER' in os.environ:
    import dj_database_url
    DATABASES = {
        'default': dj_database_url.config(
            default=get_env('DATABASE_URL'),
            conn_max_age=600,
            ssl_require=True
        )
    }
    print(f"✅ Base de données Render configurée: {DATABASES['default']['ENGINE']}")
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': get_env('ALWAYSDATA_NAME'),
            'USER': get_env('ALWAYSDATA_USER'),
            'PASSWORD': get_env('ALWAYSDATA_PASSWORD'),
            'HOST': get_env('ALWAYSDATA_HOST'),
            'PORT': 5432,
        }
    }
    print(f"✅ Base de données locale configurée: {DATABASES['default']['ENGINE']}")

# ============================================================
# IDENTITÉ DU DÉPARTEMENT
# ============================================================
# CID ne porte le nom ni le logo d'aucun Département : chacun saisit les siens dans
# les variables d'environnement de son serveur (rien n'est publié dans le dépôt).
CID_DEPARTEMENT_NOM = get_env('CID_DEPARTEMENT_NOM', 'Département d…')
CID_DEPARTEMENT_DIRECTION = get_env('CID_DEPARTEMENT_DIRECTION', "Direction de l'action sociale")
# Chemin d'une image (PNG ou JPEG) ; vide : un cadre « Espace logo » est réservé sur les courriers.
CID_DEPARTEMENT_LOGO = get_env('CID_DEPARTEMENT_LOGO', '')
# Code du département (alerte « demandeur hors département », import data·inclusion).
# Vide par défaut : chaque Département le règle (Administration → Identité du Département).
CID_DEPARTEMENT_CODE = get_env('CID_DEPARTEMENT_CODE', '')
# Adresse du support informatique, affichée sur la page de connexion (rien si vide).
CID_SUPPORT_EMAIL = get_env('CID_SUPPORT_EMAIL', '')
# Instance de démonstration ouverte à tous : « 1 » affiche un bandeau « données fictives » sur chaque page.
# Vide par défaut : jamais de bandeau chez une collectivité qui met CID en service.
CID_DEMO = get_env('CID_DEMO', '').strip().lower() in ('1', 'true', 'oui')

# ============================================================
# APPLICATIONS
# ============================================================
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.postgres',
    'core',
    'beneficiaire',
    'ged',
    'messagerie',
    'mds',
    'planning',
    'AidFi',
    'connecteurs',
    'partenaires',
    'protection_enfance',
    'insertion',
    'logement',
    'ru',
    'adultevul',
]

# ============================================================
# MIDDLEWARE
# ============================================================
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',  # sert /static/ aussi hors DEBUG (Render)
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'core.utilisateur_courant.CurrentUserMiddleware',  # auteur des modifications (AuditedMixin)
    'core.journal.JournalConsultationMiddleware',  # journal d'activité : consultations, exports
    'core.middleware_mot_de_passe.ChangementMotDePasseObligatoire',  # mot de passe provisoire à changer
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'core.authentication.middleware.ServiceSelectorMiddleware',
]

# ============================================================
# AUTHENTIFICATION
# ============================================================
AUTH_USER_MODEL = 'core.User'
LOGIN_URL = '/login/'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/'

AUTHENTICATION_BACKENDS = [
    'core.authentication.backends.CIDLocalBackend',
    'django.contrib.auth.backends.ModelBackend',
]

# ============================================================
# TEMPLATES
# ============================================================
ROOT_URLCONF = 'cid.urls'
WSGI_APPLICATION = 'cid.wsgi.application'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'django.template.context_processors.media',
                'django.template.context_processors.static',
                'core.context_processors.identite',
                'core.context_processors.vocabulaire',
                'core.context_processors.demonstration',
            ],
            'libraries': {
                'ged_tags': 'ged.ged_tags',
            },
            'builtins': ['core.templatetags.vocabulaire'],  # {{ vocab.structure|genre:"…,…" }}
        },
    },
]

# ============================================================
# MOTS DE PASSE
# ============================================================
# Sel : ajouté automatiquement par Django (un par mot de passe).
# Poivre : activé seulement si PASSWORD_PEPPER est défini (voir core/hashers.py).
# Le premier hacheur sert aux nouveaux mots de passe ; les suivants
# permettent de vérifier les anciens, re-hachés à la prochaine connexion.
# Argon2 en tête (recommandation ANSSI/OWASP, résistant aux attaques GPU/ASIC) :
# les mots de passe PBKDF2 existants restent valides et passent en Argon2
# automatiquement, à la prochaine connexion de chaque utilisateur (nécessite
# argon2-cffi, ajouté à requirements.txt).
PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.Argon2PasswordHasher',
    'django.contrib.auth.hashers.PBKDF2PasswordHasher',
    'django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher',
    'django.contrib.auth.hashers.BCryptSHA256PasswordHasher',
    'django.contrib.auth.hashers.ScryptPasswordHasher',
]
if get_env('PASSWORD_PEPPER'):
    PASSWORD_HASHERS.insert(0, 'core.hashers.PBKDF2PoivreHasher')

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {'min_length': 8},
    },
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# ============================================================
# INTERNATIONALISATION
# ============================================================
LANGUAGE_CODE = 'fr-fr'
TIME_ZONE = 'Europe/Paris'
USE_L10N = True
USE_I18N = True
USE_TZ = True

# ============================================================
# STATIC / MEDIA
# ============================================================
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
# Fichiers statiques servis depuis les dossiers sources même si collectstatic n'a pas été lancé
WHITENOISE_USE_FINDERS = True
STATICFILES_DIRS = [BASE_DIR / 'static']
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# ============================================================
# SEAWEEDFS
# ============================================================
SEAWEEDFS_MASTER_URL = get_env('SEAWEEDFS_MASTER_URL', 'http://localhost:9333')
SEAWEEDFS_VOLUME_URL = get_env('SEAWEEDFS_VOLUME_URL', 'http://localhost:8080')
SEAWEEDFS_FILER_URL = get_env('SEAWEEDFS_FILER_URL', 'http://localhost:8888')
# « 1 » : documents dans /tmp/ged_docs, pour essayer CID sans SeaweedFS. Jamais en production : ils se perdent.
# Les tests l'utilisent toujours.
GED_STOCKAGE_TEMPORAIRE = (get_env('GED_STOCKAGE_TEMPORAIRE', '').strip().lower() in ('1', 'true', 'oui')
                           or 'pytest' in sys.modules or sys.argv[1:2] == ['test'])

if 'RENDER' in os.environ:
    try:
        import seaweedfs_bin
        from seaweedfs_bin import SeaweedFS
        SEAWEEDFS_CLIENT = SeaweedFS(SEAWEEDFS_MASTER_URL)
        print("✅ SeaweedFS réel chargé")
    except ImportError:
        print("⚠️  SeaweedFS-bin non disponible, activation du MOCK INTELLIGENT")
        from ged.seaweedfs_mock import seaweedfs_client
        SEAWEEDFS_CLIENT = seaweedfs_client
else:
    from ged.seaweedfs_mock import seaweedfs_client
    SEAWEEDFS_CLIENT = seaweedfs_client
    print("✅ GED Mock activé (développement local)")

# ============================================================
# LOGGING
# ============================================================
if DEBUG:
    print("=" * 60)
    print("🔍 MODE DEBUG ACTIVÉ - CONFIGURATION RENDER:")
    print(f"   Django {sys.modules['django'].__version__}")
    print(f"   Python {sys.version}")
    print(f"   Database: {DATABASES['default'].get('ENGINE', 'N/A')}")
    print(f"   Host: {DATABASES['default'].get('HOST', 'N/A')}")
    print(f"   User Model: {AUTH_USER_MODEL}")
    print("=" * 60)
    
    LOGGING = {
        'version': 1,
        'disable_existing_loggers': False,
        'handlers': {
            'console': {
                'class': 'logging.StreamHandler',
                'level': 'DEBUG',
            },
        },
        'loggers': {
            'django': {
                'handlers': ['console'],
                'level': 'INFO',
                'propagate': True,
            },
            'django.request': {
                'handlers': ['console'],
                'level': 'DEBUG',
                'propagate': False,
            },
            'django.db.backends': {
                'handlers': ['console'],
                'level': 'WARNING',
                'propagate': False,
            },
        },
    }

if not DEBUG:
    # Hors debug, Django n'écrit pas les erreurs 500 sur la sortie standard (il envoie des mails aux admins).
    # On les envoie sur la console pour que les logs Render montrent la trace.
    LOGGING = {
        'version': 1,
        'disable_existing_loggers': False,
        'handlers': {
            'console': {
                'class': 'logging.StreamHandler',
                'level': 'ERROR',
            },
        },
        'loggers': {
            'django.request': {
                'handlers': ['console'],
                'level': 'ERROR',
                'propagate': False,
            },
            'django.security': {
                'handlers': ['console'],
                'level': 'ERROR',
                'propagate': False,
            },
        },
    }

# ============================================================
# DIVERS
# ============================================================
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    X_FRAME_OPTIONS = 'DENY'
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_BROWSER_XSS_FILTER = True
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
else:
    print("⚠️  MODE DEBUG: certaines sécurités sont désactivées")

# -----------------------------------------------------------------------------
# Courriels (invitations RSA, connecteurs/rdvsp_invitations.py). Sans serveur configuré par la DSI
# (EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend + EMAIL_HOST…), rien ne part réellement
# et rien n'est écrit dans les journaux (données personnelles).
# -----------------------------------------------------------------------------
EMAIL_BACKEND = os.environ.get("EMAIL_BACKEND", "django.core.mail.backends.dummy.EmailBackend")
EMAIL_HOST = os.environ.get("EMAIL_HOST", "localhost")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = os.environ.get("EMAIL_USE_TLS", "1") == "1"
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "ne-pas-repondre@cid.invalid")
# Adresses de l'UAGAF pour les AFASE envoyées par mail (séparées par des virgules) ; à défaut, les agents du service
AFASE_UAGAF_EMAILS = [e.strip() for e in os.environ.get("AFASE_UAGAF_EMAILS", "").split(",") if e.strip()]
