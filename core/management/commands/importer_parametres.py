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
Charge les paramètres du Département (identité, adresses, règles du RDAS, plafonds) depuis un CSV unique :
    modele;champ;valeur
    IdentiteDepartement;code;04
    ParametresAides;secours_montant_urgence;46
    ParametresRSA;duree_min_mois;3
Même format que la page Administration → Import général des paramètres (voir core/parametres_import.py).
Utile pour un autre département : on remplace le fichier, pas le code.
"""
from django.core.management.base import BaseCommand, CommandError

from core.parametres_import import ErreurImport, importer


class Command(BaseCommand):
    help = "Importe les paramètres départementaux depuis un CSV (modele;champ;valeur)."

    def add_arguments(self, parser):
        parser.add_argument('fichier')

    def handle(self, *args, **options):
        with open(options['fichier'], 'rb') as f:
            contenu = f.read()
        try:
            n = importer(contenu)
        except ErreurImport as exc:
            raise CommandError(str(exc))
        self.stdout.write(self.style.SUCCESS(f"{n} paramètre(s) importé(s)."))
