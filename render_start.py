# =============================================================================
# CID - Application web pour les Maisons départementales de la solidarité
# Copyright (C) 2026 Frederic COTTA
# Assistance technique : IA
#
# SPDX-License-Identifier: AGPL-3.0-or-later
#
# Ce programme est un logiciel libre : vous pouvez le redistribuer et/ou le
# modifier selon les termes de la Licence Publique Générale Affero GNU publiée
# par la Free Software Foundation, soit la version 3 de la licence, soit (à
# votre gré) toute version ultérieure.
#
# Ce programme est distribué dans l'espoir qu'il sera utile, mais SANS AUCUNE
# GARANTIE. Voir le fichier LICENCE.md ou <https://gnu.org> pour
# plus de détails.
# =============================================================================

# =============================================================================
# © AGPL3 - CID - Developpeur : Frederic COTTA
# Assistance technique: l'IA
# Interdiction de réutilisation commerciale
# =============================================================================
# render_start.py
#!/usr/bin/env python
"""
Script de démarrage pour Render - VERSION AVEC MIGRATIONS GLOBALES
"""
import os
import sys
import django

print("🔧 [Render] Démarrage...")

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "cid.settings")

try:
    django.setup()
    print("✅ Django setup OK")
except Exception as e:
    print(f"❌ Django setup FAILED: {e}")
    sys.exit(1)

# ============================================================
# Étape 0 : Installation complète (migrations + données de base)
# ============================================================
print("🔧 [Render] Exécution de l'installation...")
from django.core.management import call_command
call_command('install', '--no-input')

# ============================================================
# 🆕 Optionnel : Données de test (à COMMENTER après 1er déploiement)
# ============================================================
print("📦 [Render] Création des données de test (init2)...")
call_command('init2')   # ← À COMMENTER ou SUPPRIMER après le premier déploiement

# Jeu de données fictives complet (docs/DONNEES_FICTIVES.md) : créé une seule fois, ne bloque jamais le démarrage
print("📦 [Render] Jeu de données fictives (init_demo)...")
try:
    call_command('init_demo')
except Exception as e:
    print(f"⚠️  init_demo non exécuté (le démarrage continue) : {e}")

# ============================================================
# Étape 1 : Migrations (au cas où install ne les aurait pas faites)
# Les fichiers de migration sont versionnés dans GitHub :
# on se contente de les appliquer, on n'en crée jamais sur le serveur.
# ============================================================
print("📦 Étape 1: Application des migrations...")
try:
    call_command('migrate', '--noinput', verbosity=1)
    print("✅ Migrations OK")
except Exception as e:
    print(f"⚠️  Erreur migrations (on continue): {e}")

# Fichiers statiques (logo, scripts) collectés pour WhiteNoise
print("📦 Collecte des fichiers statiques...")
call_command('collectstatic', '--noinput', verbosity=0)

# ============================================================
# Étape 2 : Superuser (fallback si pas créé par install)
# ============================================================
print("👤 Étape 2: Superuser...")
try:
    from django.contrib.auth import get_user_model
    User = get_user_model()
    
    ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "Admin1234!")
    ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin@example.com")
    
    if not User.objects.filter(username=ADMIN_USERNAME).exists():
        User.objects.create_superuser(
            username=ADMIN_USERNAME,
            password=ADMIN_PASSWORD,
            email=ADMIN_EMAIL,
            matricule="ADMIN_RENDER"
        )
        print(f"✅ Superuser '{ADMIN_USERNAME}' créé")
    else:
        print(f"ℹ️ Superuser '{ADMIN_USERNAME}' existe déjà")
except Exception as e:
    print(f"⚠️  Superuser warning (continuing): {e}")

# ============================================================
# Étape 3 : Permissions (ancien, peut être supprimé si install suffit)
# ============================================================
print("🔐 Étape 3: Permissions...")
try:
    from core.models import Profil
    from django.core.management import call_command
    
    if Profil.objects.count() == 0:
        print("⚠️  Aucun profil détecté. Initialisation...")
        call_command('init_profils', verbosity=0)
        print("✅ Permissions initialisées")
    else:
        print(f"✅ {Profil.objects.count()} profils déjà présents")
except Exception as e:
    print(f"⚠️  Permissions warning (continuing): {e}")

# ============================================================
# Étape 4 : Démarrer Gunicorn
# ============================================================
print("🚀 Étape 4: Lancement Gunicorn...")

render_port = os.environ.get('PORT', '8000')
bind_address = f"0.0.0.0:{render_port}"

print(f"   → Binding sur {bind_address}")

cmd = [
    "gunicorn",
    "cid.wsgi:application",
    "--bind", bind_address,
    "--timeout", "120",
    "--workers", "2",
    "--access-logfile", "-",
    "--error-logfile", "-"
]

try:
    os.execvp(cmd[0], cmd)
except Exception as e:
    print(f"❌ Erreur critique lors du lancement de Gunicorn: {e}")
    sys.exit(1)
