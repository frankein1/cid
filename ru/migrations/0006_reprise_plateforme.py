from django.db import migrations

ANCIEN_CODE, ANCIEN_NOM = "PLATEFORME_13", "Plateforme 13 à votre écoute"


def reprendre(apps, schema_editor):
    """Les demandes déjà reçues par la plateforme gardent son nom, désormais saisi en administration.
    Aucune demande de ce type : rien n'est créé."""
    Demande = apps.get_model("ru", "DemandeRelationUsager")
    anciennes = Demande.objects.filter(canal=ANCIEN_CODE)
    if anciennes.exists():
        service, _ = apps.get_model("core", "ServiceLocal").objects.get_or_create(usage="PLATEFORME", nom=ANCIEN_NOM)
        anciennes.update(canal="PLATEFORME", plateforme=service)


def revenir(apps, schema_editor):
    Demande = apps.get_model("ru", "DemandeRelationUsager")
    Demande.objects.filter(canal="PLATEFORME").update(canal=ANCIEN_CODE, plateforme=None)


class Migration(migrations.Migration):

    dependencies = [("ru", "0005_services_locaux")]

    operations = [migrations.RunPython(reprendre, revenir)]
