# beneficiaire/migrations/0019_numero_dossier_ase.py
"""« Numéro GENESIS » (nom d'un logiciel) devient « N° de dossier ASE » : même donnée, nom neutre."""

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("beneficiaire", "0018_rappels_rdv"),
    ]

    operations = [
        migrations.RenameField(model_name="beneficiaire", old_name="numero_genesis", new_name="numero_dossier_ase"),
        migrations.AlterField(
            model_name="beneficiaire",
            name="numero_dossier_ase",
            field=models.CharField(
                blank=True, max_length=50, null=True, verbose_name="N° de dossier ASE",
                help_text="Numéro du dossier dans le logiciel de protection de l'enfance du Département",
            ),
        ),
    ]
