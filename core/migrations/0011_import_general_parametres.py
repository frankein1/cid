# core/migrations/0011_import_general_parametres.py
"""Entrée de menu « Import général des paramètres » (modèle proxy : aucune table)."""

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0010_retrait_references_locales"),
    ]

    operations = [
        migrations.CreateModel(
            name="ImportGeneralParametres",
            fields=[],
            options={
                "verbose_name": "Import général des paramètres",
                "verbose_name_plural": "Import général des paramètres",
                "proxy": True,
                "indexes": [],
                "constraints": [],
            },
            bases=("core.identitedepartement",),
        ),
    ]
