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

# insertion/management/commands/init_insertion.py
"""
Types d'actions d'insertion (typologie commune à toutes les MDS). Idempotent : crée les types manquants,
ne modifie jamais un type existant (libellé ou ordre ajustés en administration). Lancé par « install ».
"""
from django.core.management.base import BaseCommand

TYPES = [
    ("accompagnement-global", "Accompagnement global et socioprofessionnel"),
    ("projet-professionnel", "Construction du projet professionnel"),
    ("emploi", "Accès à l'emploi"),
    ("formation", "Formation et qualification"),
    ("savoirs-de-base", "Savoirs de base, français, illettrisme"),
    ("iae", "Insertion par l'activité économique (chantiers, SIAE)"),
    ("creation-activite", "Création ou reprise d'activité"),
    ("sante", "Santé, handicap, accès aux soins"),
    ("remobilisation", "Remobilisation sociale et lien social"),
    ("mobilite", "Mobilité"),
    ("garde-enfants", "Garde d'enfants"),
    ("logement", "Logement et cadre de vie"),
    ("budget-droits", "Budget et accès aux droits"),
    ("benevolat", "Bénévolat et citoyenneté"),
    ("savoir-etre", "Savoir-être, codes socioculturels, culture"),
    ("publics-specifiques", "Publics spécifiques (jeunes, seniors, femmes, gens du voyage, détention…)"),
]

ORGANISMES = [("France Travail", "FRANCE_TRAVAIL"), ("CAF", "CAF")]


class Command(BaseCommand):
    help = "Crée les types d'actions d'insertion et les organismes de réorientation de base manquants (RSA – Insertion)"

    def handle(self, *args, **options):
        from insertion.models import TypeActionInsertion
        crees = 0
        for ordre, (code, libelle) in enumerate(TYPES, start=1):
            _, cree = TypeActionInsertion.objects.get_or_create(code=code, defaults={"libelle": libelle, "ordre": ordre * 10})
            crees += cree
        self.stdout.write(self.style.SUCCESS(f"✅ Types d'actions d'insertion : {crees} créé(s), "
                                             f"{TypeActionInsertion.objects.count()} au total"))
        # Organismes de réorientation de base (les associations s'ajoutent dans CID, propres à chaque territoire)
        from insertion.models import OrganismeOrientation
        for nom, categorie in ORGANISMES:
            if not OrganismeOrientation.objects.filter(categorie=categorie).exists():
                OrganismeOrientation.objects.create(nom=nom, categorie=categorie)
