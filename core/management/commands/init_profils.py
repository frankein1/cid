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

# 📁 Emplacement : core/management/commands/init_profils.py
from django.core.management.base import BaseCommand
from django.core.management import call_command
from core.missions import DEFINITIONS
from core.models import Profil, Capacite


class Command(BaseCommand):
    help = "Initialise les profils métier (sans permissions Django, sans doublon)"

    def handle(self, *args, **options):
        self.stdout.write("🔧 Initialisation des profils métier...")

        # 1. S’assurer que les capacités existent
        call_command('init_capacites')

        # 2. S’assurer que AFASE est initialisé
        call_command('init_afase')

        # 3. Définition des profils (code, nom, capacités)
        CAPACITES_CADRE = [
            'peut_voir', 'peut_lister', 'peut_creer', 'peut_modifier',
            'peut_instruire', 'peut_valider', 'peut_decider', 'peut_voir_stats',
            'ged_televerser', 'ged_valider', 'ged_supprimer',
            'planning_generer', 'planning_bloquer', 'planning_exporter', 'planning_convoquer',
            'peut_gestion_aides_aidfi', 'peut_valider_cheque_aidfi',
            'peut_consulter_tous_usagers', 'rgpd_archiver',
            'ip_piloter', 'ase_piloter',
            'rsa_actions_locales', 'voir_journal_activite',
        ]

        PROFILS = [
            # ---------------- MISSIONS, confiées agent par agent (core/missions.py) ----------------
            *({"code": code, "nom": f"Mission – {libelle}", "capacites": capacites}
              for _, code, libelle, capacites in DEFINITIONS),
            {
                "code": "RU_SAS",
                "nom": "Relation Usager – gestion SAS",
                "capacites": ['ru_gerer_sas']
            },
            {
                "code": "MDS_ADMINISTRATIFS",
                "nom": "MDS Administratifs",
                "capacites": [
                    'peut_voir', 'peut_lister', 'peut_creer', 'peut_voir_stats',
                    'peut_consulter_tous_usagers',
                    'planning_convoquer',
                ]
            },
            {
                "code": "MDS_AGENTS_SOCIAUX",
                "nom": "Agents Sociaux MDS",
                "capacites": [
                    'peut_voir', 'peut_lister', 'peut_creer', 'peut_modifier',
                    'peut_instruire', 'ged_televerser', 'peut_gestion_aides_aidfi',
                    'peut_consulter_tous_usagers',
                    # IP, mesures ASE, adultes vulnérables : missions, agent par agent
                ]
            },
            {
                "code": "MDS_CADRES",
                "nom": "Cadres MDS",
                "capacites": CAPACITES_CADRE
            },

            # ---------------- ENCADREMENT MDS (droits de cadre) ----------------
            {"code": "MDS_RESPONSABLE", "nom": "Responsable de MDS", "capacites": CAPACITES_CADRE},
            {"code": "MDS_ADJOINT_RESPONSABLE", "nom": "Adjoint au responsable de MDS", "capacites": CAPACITES_CADRE},
            {"code": "MDS_DIRECTION_TERRITOIRE", "nom": "Direction de MDS de territoire", "capacites": CAPACITES_CADRE},
            {"code": "MDS_ADJOINT_PREVENTION", "nom": "Adjoint prévention sociale", "capacites": CAPACITES_CADRE},
            {"code": "MDS_ADJOINT_ENFANCE_FAMILLE", "nom": "Adjoint enfance famille", "capacites": CAPACITES_CADRE},

            # ---------------- MDS DE TERRITOIRE : droits à définir ----------------
            {"code": "MDS_MEDECIN_REFERENT", "nom": "Médecin référent", "capacites": []},
            # Peut décider et remettre les CAP en l'absence du cadre (autres droits à définir)
            {"code": "MDS_SECRETARIAT_GENERAL", "nom": "Secrétariat général", "capacites": ['peut_valider_cheque_aidfi']},

            # ---------------- DIRECTIONS (enfance-famille, action sociale, PMI...) : droits à définir ----------------
            {"code": "DIR_DIRECTION", "nom": "Direction (directions centrales)", "capacites": ['stats_departement']},
            {"code": "DIR_CADRE", "nom": "Cadre de direction", "capacites": ['stats_departement']},
            {"code": "DIR_SECRETARIAT", "nom": "Secrétariat de direction", "capacites": []},

            # ---------------- DGA SOLIDARITÉS : droits à définir ----------------
            {"code": "DGA_DIRECTION", "nom": "Direction générale adjointe", "capacites": []},
            {"code": "DGA_ADJOINT", "nom": "Adjoint DGA", "capacites": []},
            {"code": "DGA_CHARGE_MISSION", "nom": "Chargé de mission DGA", "capacites": []},
            {"code": "DGA_SECRETARIAT", "nom": "Secrétariat DGA", "capacites": []},

            # ---------------- ADMINISTRATION DES COMPTES (sans accès aux dossiers) ----------------
            {"code": "GESTIONNAIRE_ACCES", "nom": "Gestionnaire des accès", "capacites": ['peut_gerer_acces']},

            # ---------------- PAIERIE DÉPARTEMENTALE ----------------
            {"code": "REGISSEUR_CENTRAL", "nom": "Régisseur central (paierie)", "capacites": ['cap_regie_centrale']},
            # ---------------- SERVICE DE CONTRÔLE (AFASE) ----------------
            # ---------------- PROTECTION DE L'ENFANCE ----------------
            {"code": "CRIP", "nom": "CRIP (cellule de recueil des informations préoccupantes)",
             "capacites": ['ip_crip', 'peut_consulter_tous_usagers']},
            {"code": "PIEF", "nom": "Inspecteur enfance famille (PIEF)",
             "capacites": ['ip_pief', 'peut_voir_stats', 'peut_consulter_tous_usagers']},
            {"code": "ACCUEIL_FAMILIAL", "nom": "Service de l'accueil familial", "capacites": ['af_gerer']},
            {"code": "ADOPTION", "nom": "Service adoption", "capacites": ['adoption_gerer']},
            {"code": "MDS_PMI_INFANTILE", "nom": "Protection infantile (PMI)",
             "capacites": ['peut_voir', 'peut_lister', 'peut_creer', 'peut_modifier', 'ged_televerser', 'ip_evaluer', 'ase_referent']},
            {"code": "MDS_PMI_MATERNELLE", "nom": "Protection maternelle (PMI)",
             "capacites": ['peut_voir', 'peut_lister', 'peut_creer', 'peut_modifier', 'ged_televerser', 'ip_evaluer', 'ase_referent']},
            # ---------------- RSA – INSERTION (pôles insertion : module RSA uniquement) ----------------
            {"code": "POLE_INSERTION_ADMINISTRATIF", "nom": "Pôle insertion – administratif",
             "capacites": ['rsa_pole_admin', 'rsa_referentiel']},
            {"code": "POLE_INSERTION_CADRE", "nom": "Pôle insertion – cadre",
             "capacites": ['rsa_pole_cadre', 'rsa_referentiel', 'peut_voir_stats']},
            {"code": "POLE_INSERTION_MEDECIN", "nom": "Pôle insertion – médecin",
             "capacites": ['rsa_pole_medecin']},
            # ---------------- SERVICE LOGEMENT (prévention des expulsions) ----------------
            {"code": "SL_CADRE", "nom": "Service Logement – cadres et adjoint",
             "capacites": ['expulsion_sl_gestion', 'expulsion_sl_pilotage', 'expulsion_sl_stats']},
            {"code": "SL_SECRETARIAT", "nom": "Service Logement – secrétariat", "capacites": ['expulsion_sl_stats']},
            {"code": "SL_AGENT_ADMINISTRATIF", "nom": "Service Logement – agents administratifs",
             "capacites": ['expulsion_sl_gestion']},
            {"code": "SERVICE_CONTROLE_AFASE", "nom": "UAGAF (unité administrative de gestion des aides financières)", "capacites": ['afase_controle']},

            {
                "code": "SUPER_ADMIN",
                "nom": "Super Administrateur",
                "capacites": "__all__"
            }
        ]

        for p in PROFILS:
            profil, created = Profil.objects.get_or_create(
                code=p["code"],
                defaults={"nom": p["nom"], "actif": True}
            )

            if not created and profil.est_mission:      # nom, activation et droits réglés par le Département : gardés
                continue

            if not created:
                profil.nom = p["nom"]
                profil.actif = True
                profil.save()

            # Attribution des capacités
            if p["capacites"] == "__all__":
                profil.capacites.set(Capacite.objects.filter(actif=True))
            else:
                capacites = Capacite.objects.filter(code__in=p["capacites"], actif=True)
                profil.capacites.set(capacites)

            self.stdout.write(self.style.SUCCESS(f"✅ {profil.nom} ({len(profil.capacites.all())} capacités)"))

        self.stdout.write(self.style.SUCCESS("\n✅ Profils initialisés avec succès."))
