# =============================================================================
# CID - Application web de gestion des dossiers sociaux numériques
# Copyright (c) 2026 Frederic Cotta & Eric Janoyer
# assistance technique : IA
# SPDX-License-identifier : AGPL-3.0-or-later
# ce programme est un logiciel libre tel que défini dans la licence AGPL et distribué dans l'espoir
# qu'il sera utile, mais sans aucune garantie. Il vous appartient donc de souscrire, si vous le souhaitez,
# un contrat de maintenance (auprès du prestataire de votre choix) afin d'en garantir l'installation
# et la disponibilité.
# =============================================================================

# core/management/commands/importer_classeur.py
"""
Charge le classeur Excel du Département (structures, services, missions, agents), sans limite de nombre d'agents :
    python manage.py importer_classeur departement.xlsx --auteur admin              # vérifie seulement
    python manage.py importer_classeur departement.xlsx --auteur admin --enregistrer
Même vérification que la page Administration → Classeur du Département (voir core/classeur.py).
"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from core import classeur
from core.parametres_import import ErreurImport


class Command(BaseCommand):
    help = "Importe le classeur Excel du Département (structures, services, missions, agents)."

    def add_arguments(self, parser):
        parser.add_argument("fichier")
        parser.add_argument("--auteur", required=True, help="identifiant d'un super-administrateur")
        parser.add_argument("--enregistrer", action="store_true", help="sans cette option : vérification seulement")

    def handle(self, *args, **options):
        auteur = get_user_model().objects.filter(username=options["auteur"], is_superuser=True, is_active=True).first()
        if auteur is None:
            raise CommandError("--auteur : super-administrateur inconnu.")
        try:
            with open(options["fichier"], "rb") as f:
                grilles = classeur.lire(f.read())
            bilan = classeur.traiter(grilles, auteur, limite=None)
            for b in bilan:
                self.stdout.write(f"{b['onglet']} : {b['resume']}")
                for ligne in b["lignes"]:
                    for erreur in ligne["erreurs"]:
                        self.stderr.write(f"  ligne {ligne['n']} ({ligne['cle']}) : {erreur}")
            if any(b["resume"]["erreur"] for b in bilan):
                raise CommandError("Le classeur contient des erreurs : rien n'a été enregistré.")
            if options["enregistrer"]:
                classeur.traiter(grilles, auteur, enregistrer=True, limite=None)
                self.stdout.write(self.style.SUCCESS("Classeur enregistré."))
            else:
                self.stdout.write("Vérification seulement : ajoutez --enregistrer pour enregistrer.")
        except (ErreurImport, OSError) as exc:
            raise CommandError(str(exc))
