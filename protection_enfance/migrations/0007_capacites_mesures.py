# protection_enfance/migrations/0007_capacites_mesures.py
"""Capacités des mesures de protection, ajoutées aux profils de base s'ils existent. Faite en migration pour que le
serveur les ait sans relancer init_profils, qui remettrait les profils personnalisés à leurs valeurs d'origine."""
from django.db import migrations

CAPACITES = [
    ('ase_piloter', "Mesures de protection – Ouvrir, renouveler et terminer les mesures de sa MDS (AED, AEMO, TISF, placements)",
     'ip_piloter'),
    ('ase_referent', "Mesures de protection – Peut être référent d'une mesure (suivi, lieux d'accueil)", 'ip_evaluer'),
]


def ajouter(apps, schema_editor):
    Capacite = apps.get_model('core', 'Capacite')
    Profil = apps.get_model('core', 'Profil')
    for code, nom, comme in CAPACITES:
        profils = Profil.objects.filter(capacites__code=comme)
        if not profils.exists():          # base neuve : init_profils s'en charge
            continue
        capacite, _ = Capacite.objects.get_or_create(code=code, defaults={'nom': nom, 'actif': True})
        for profil in profils:
            profil.capacites.add(capacite)


class Migration(migrations.Migration):
    dependencies = [('protection_enfance', '0006_mesures_protection'), ('core', '0013_services_locaux')]
    operations = [migrations.RunPython(ajouter, migrations.RunPython.noop)]
