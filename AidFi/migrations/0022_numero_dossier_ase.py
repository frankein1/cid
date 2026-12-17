# AidFi/migrations/0022_numero_dossier_ase.py
"""« Numéro GENESIS » (nom d'un logiciel) devient « N° de dossier ASE » : même donnée, nom neutre."""

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("AidFi", "0021_libelle_paierie"),
    ]

    operations = [
        migrations.RenameField(model_name="demandeafase", old_name="numero_genesis", new_name="numero_dossier_ase"),
    ]
