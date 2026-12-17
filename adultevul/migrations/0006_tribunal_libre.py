# adultevul/migrations/0006_tribunal_libre.py
"""Le parquet compétent devient un nom libre (« Tribunal judiciaire de … »), proposé d'après la liste
de l'administration (Identité du Département). Les anciens codes sont convertis en noms."""

from django.db import migrations, models

# Anciens codes de la liste fermée (premiers essais de CID) → nom du tribunal.
ANCIENS = {"AIX": "Tribunal judiciaire d'Aix-en-Provence", "MARSEILLE": "Tribunal judiciaire de Marseille",
           "TARASCON": "Tribunal judiciaire de Tarascon"}


def convertir(apps, schema_editor):
    Situation = apps.get_model("adultevul", "SituationAdulteVulnerable")
    for code, nom in ANCIENS.items():
        Situation.objects.filter(tribunal=code).update(tribunal=nom)


def retablir(apps, schema_editor):
    Situation = apps.get_model("adultevul", "SituationAdulteVulnerable")
    for code, nom in ANCIENS.items():
        Situation.objects.filter(tribunal=nom).update(tribunal=code)


class Migration(migrations.Migration):

    dependencies = [
        ("adultevul", "0005_aide_sociale_textes_generiques"),
    ]

    operations = [
        migrations.AlterField(
            model_name="situationadultevulnerable",
            name="tribunal",
            field=models.CharField(
                blank=True, max_length=150, verbose_name="Parquet compétent",
                help_text="Tribunal judiciaire, ex. « Tribunal judiciaire de Ville Centre » (liste proposée : "
                          "Administration → Identité du Département).",
            ),
        ),
        migrations.RunPython(convertir, retablir),
    ]
