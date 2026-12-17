# ru/migrations/0004_reference_accueil.py
"""« N° SAP » (nom d'un logiciel) devient « N° du logiciel d'accueil » : même donnée, nom neutre."""

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("ru", "0003_rdv_agenda_courrier"),
    ]

    operations = [
        migrations.RenameField(model_name="demanderelationusager", old_name="reference_sap", new_name="reference_accueil"),
        migrations.AlterField(
            model_name="demanderelationusager",
            name="reference_accueil",
            field=models.CharField(blank=True, max_length=80, verbose_name="N° du logiciel d'accueil"),
        ),
    ]
