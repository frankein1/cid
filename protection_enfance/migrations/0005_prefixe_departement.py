# protection_enfance/migrations/0005_prefixe_departement.py
"""Numéros d'IP : préfixe tiré du code du département (Identité du Département), plus de « D13 » en dur.
Les numéros déjà attribués ne changent pas."""

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("protection_enfance", "0004_binome_derogation"),
    ]

    operations = [
        migrations.AlterField(
            model_name="numerocounter",
            name="prefix",
            field=models.CharField(default="IP", max_length=10, unique=True),
        ),
    ]
