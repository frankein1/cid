from django.db import migrations

ANCIEN_NOM = "MECS la Draille"


def reprendre(apps, schema_editor):
    """Des fiches répondent déjà à la question sur cet accueil : son nom est gardé, désormais modifiable en
    administration. Aucune réponse enregistrée : rien n'est créé."""
    if apps.get_model("logement", "FicheHebergement").objects.filter(donnees__has_key="mecs").exists():
        apps.get_model("core", "ServiceLocal").objects.get_or_create(usage="MERE_ENFANT", nom=ANCIEN_NOM)


class Migration(migrations.Migration):

    dependencies = [("core", "0013_services_locaux"), ("logement", "0022_services_locaux")]

    operations = [migrations.RunPython(reprendre, migrations.RunPython.noop)]
