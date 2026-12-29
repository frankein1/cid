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

# protection_enfance/migrations/0010_capacites_dossiers.py
"""Capacités et profils « accueil familial » et « adoption », pour un serveur déjà installé (sans relancer init_profils).
Aucun agent ne les reçoit : l'administrateur choisit qui voit ces dossiers."""
from django.db import migrations

AJOUTS = [
    ('af_gerer', "Assistants familiaux – Gérer les agréments (instruction, places, contrôles)",
     'ACCUEIL_FAMILIAL', "Service de l'accueil familial"),
    ('adoption_gerer', "Adoption – Gérer les candidatures et les pupilles de l'État", 'ADOPTION', "Service adoption"),
]


def ajouter(apps, schema_editor):
    Capacite, Profil = apps.get_model('core', 'Capacite'), apps.get_model('core', 'Profil')
    if not Profil.objects.exists():          # base neuve : init_capacites et init_profils s'en chargent
        return
    for code, nom, code_profil, nom_profil in AJOUTS:
        capacite, _ = Capacite.objects.get_or_create(code=code, defaults={'nom': nom, 'actif': True})
        profil, _ = Profil.objects.get_or_create(code=code_profil, defaults={'nom': nom_profil})
        profil.capacites.add(capacite)


class Migration(migrations.Migration):
    dependencies = [('protection_enfance', '0009_dossiers_ase')]
    operations = [migrations.RunPython(ajouter, migrations.RunPython.noop)]
