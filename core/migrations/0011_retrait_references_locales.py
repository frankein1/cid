# core/migrations/0011_retrait_references_locales.py
"""Identité du Département : formule de signature, tribunaux judiciaires, adresse de l'ARS.
Directions des services : codes neutres (plus de sigles propres à un Département)."""

from django.db import migrations, models

ANCIENS_CODES = {"DITAS": "ACTION_SOCIALE", "DEF": "ENFANCE_FAMILLE"}


def renommer_directions(apps, schema_editor):
    Service = apps.get_model("core", "Service")
    for ancien, nouveau in ANCIENS_CODES.items():
        Service.objects.filter(direction=ancien).update(direction=nouveau)


def retablir_directions(apps, schema_editor):
    Service = apps.get_model("core", "Service")
    for ancien, nouveau in ANCIENS_CODES.items():
        Service.objects.filter(direction=nouveau).update(direction=ancien)


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0010_vocabulaire_territoire"),
    ]

    operations = [
        migrations.AddField(
            model_name="identitedepartement",
            name="signature_delegation",
            field=models.CharField(
                blank=True, max_length=200, verbose_name="Formule de signature par délégation",
                help_text="En bas des courriers signés au nom du Département, ex. « Pour la Présidente du Conseil "
                          "départemental, et par délégation, ». Vide : « Pour le Président du Conseil départemental, et par "
                          "délégation, ».",
            ),
        ),
        migrations.AddField(
            model_name="identitedepartement",
            name="tribunaux",
            field=models.TextField(
                blank=True, verbose_name="Tribunaux judiciaires",
                help_text="Un par ligne, ex. « Tribunal judiciaire de Ville Centre ». Proposés dans les demandes de "
                          "protection juridique (majeurs vulnérables) ; un autre nom peut toujours être saisi.",
            ),
        ),
        migrations.AddField(
            model_name="identitedepartement",
            name="adresse_ars",
            field=models.TextField(
                blank=True, verbose_name="Adresse de l'ARS (délégation départementale)",
                help_text="Sur plusieurs lignes, ajoutée sous « Monsieur le Médecin inspecteur de l'Agence régionale de santé » "
                          "dans les signalements à l'ARS. Vide : l'adresse est à compléter sur le courrier.",
            ),
        ),
        migrations.AlterField(
            model_name="identitedepartement",
            name="code",
            field=models.CharField(
                blank=True, max_length=3, verbose_name="Code du département",
                help_text="Ex. 04, 2A, 974. Sert à l'alerte « demandeur hors département » et à l'import data·inclusion.",
            ),
        ),
        migrations.AlterField(
            model_name="service",
            name="direction",
            field=models.CharField(
                max_length=100,
                choices=[("ACTION_SOCIALE", "Direction de l'action sociale territoriale"),
                         ("ENFANCE_FAMILLE", "Direction enfance-famille")],
            ),
        ),
        migrations.RunPython(renommer_directions, retablir_directions),
        migrations.AlterField(
            model_name="profil",
            name="code",
            field=models.CharField(
                help_text="Code du profil (ex: MDS_Cadres, Direction_Action_Sociale)", max_length=100, unique=True,
            ),
        ),
    ]
