# =============================================================================
# CID - Application web pour les Maisons Départementales de la Solidarité
# Copyright (c) 2026 Frederic Cotta & Eric Janoyer
# assistance technique : IA
# SPDX-License-identifier : AGPL-3.0-or-later
# ce programme est un logiciel libre tel que défini dans la licence AGPL et distribué dans l'espoir
# qu'il sera utile, mais sans aucune garantie. Il vous appartient donc de souscrire, si vous le souhaitez,
# un contrat de maintenance (auprès du prestataire de votre choix) afin d'en garantir l'installation
# et la disponibilité.
# =============================================================================

# core/management/commands/importer_parametres.py
"""
Charge les règles départementales (plafonds, durées, montants) depuis un CSV unique :
    modele;champ;valeur
    ParametresAides;secours_montant_urgence;46
    ParametresRSA;duree_min_mois;3
Une valeur vide efface le paramètre. Les modèles et champs inconnus sont refusés avant toute écriture.
Utile pour un autre département : on remplace le fichier, pas le code.
"""
import csv
from decimal import InvalidOperation

from django.apps import apps
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

MODELES_AUTORISES = {
    'ParametresAides': 'AidFi.ParametresAides',
    'ParametresRSA': 'insertion.ParametresRSA',
}


class Command(BaseCommand):
    help = "Importe les paramètres départementaux depuis un CSV (modele;champ;valeur)."

    def add_arguments(self, parser):
        parser.add_argument('fichier')

    def handle(self, *args, **options):
        with open(options['fichier'], encoding='utf-8-sig', newline='') as f:
            lignes = [l for l in csv.DictReader(f, delimiter=';')]
        mises = []
        for n, ligne in enumerate(lignes, start=2):
            nom_modele = (ligne.get('modele') or '').strip()
            if nom_modele not in MODELES_AUTORISES:
                raise CommandError(f"Ligne {n} : modèle inconnu « {nom_modele} ».")
            modele = apps.get_model(MODELES_AUTORISES[nom_modele])
            champ = (ligne.get('champ') or '').strip()
            try:
                modele._meta.get_field(champ)
            except Exception:
                raise CommandError(f"Ligne {n} : champ inconnu « {champ} » sur {nom_modele}.")
            brut = (ligne.get('valeur') or '').strip()
            try:
                valeur = modele._meta.get_field(champ).to_python(brut) if brut else None
            except Exception:
                raise CommandError(f"Ligne {n} : valeur « {brut} » invalide pour {champ}.")
            mises.append((modele, champ, valeur))
        with transaction.atomic():
            for modele, champ, valeur in mises:
                instance = modele.objects.first() or modele()
                setattr(instance, champ, valeur)
                instance.save()
        self.stdout.write(self.style.SUCCESS(f"{len(mises)} paramètre(s) importé(s)."))
