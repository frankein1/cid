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

# core/migrations/0014_missions.py
"""Missions confiées agent par agent, pour un serveur déjà installé (sans relancer init_profils, qui remettrait les
profils personnalisés à leurs valeurs d'origine). Personne ne perd un dossier :
  - chaque agent social garde le droit d'évaluer les IP, devenu une mission à décocher ;
  - il garde les mesures ASE dont il est référent, par la mission correspondante ;
  - il reçoit la mission « adultes vulnérables », qui lui manquait ; les cadres de MDS, le pilotage."""
from django.db import migrations

CAPACITES = [
    ('ase_aed', "Mesures de protection – Peut être référent d'une AED"),
    ('ase_aemo', "Mesures de protection – Peut être référent d'une AEMO"),
    ('ase_tisf', "Mesures de protection – Peut être référent d'une intervention TISF"),
    ('ase_accueil', "Mesures de protection – Peut être référent d'un accueil provisoire ou d'un placement"),
    ('ase_jeune_majeur', "Mesures de protection – Peut être référent d'un jeune majeur"),
]
MISSIONS = [
    ("MISSION_IP", "Évaluer les informations préoccupantes (enfance)", ["ip_evaluer"]),
    ("MISSION_AED", "Suivre les aides éducatives à domicile (AED)", ["ase_aed"]),
    ("MISSION_AEMO", "Suivre les actions éducatives en milieu ouvert (AEMO)", ["ase_aemo"]),
    ("MISSION_TISF", "Suivre les interventions TISF", ["ase_tisf"]),
    ("MISSION_ACCUEIL", "Suivre les accueils provisoires et les placements", ["ase_accueil"]),
    ("MISSION_JEUNES_MAJEURS", "Suivre les jeunes majeurs", ["ase_jeune_majeur"]),
    ("MISSION_AV", "Évaluer les adultes vulnérables", ["peut_voir", "av_evaluer"]),
    ("MISSION_AV_PILOTE", "Piloter les adultes vulnérables (cadre : qualification, visa)",
     ["peut_voir", "peut_lister", "av_piloter", "av_evaluer"]),
]
ANCIENS = {"MISSION_AV": "AV_EVALUATEUR", "MISSION_AV_PILOTE": "AV_PILOTE"}
CADRES_MDS = ("MDS_CADRES", "MDS_RESPONSABLE", "MDS_ADJOINT_RESPONSABLE", "MDS_DIRECTION_TERRITOIRE",
              "MDS_ADJOINT_PREVENTION", "MDS_ADJOINT_ENFANCE_FAMILLE")
PAR_TYPE = {"TISF": "MISSION_TISF", "AED": "MISSION_AED", "AEMO": "MISSION_AEMO", "PLACEMENT": "MISSION_ACCUEIL",
            "ACCUEIL_PROVISOIRE": "MISSION_ACCUEIL", "JEUNE_MAJEUR": "MISSION_JEUNES_MAJEURS"}


def installer(apps, schema_editor):
    Capacite, Profil, User = (apps.get_model('core', m) for m in ('Capacite', 'Profil', 'User'))
    if not Profil.objects.exists():          # base neuve : init_capacites et init_profils s'en chargent
        return
    nouvelles = [Capacite.objects.get_or_create(code=c, defaults={'nom': n, 'actif': True})[0] for c, n in CAPACITES]
    for admin in Profil.objects.filter(code="SUPER_ADMIN"):
        admin.capacites.add(*nouvelles)
    missions = {}
    for code, libelle, capacites in MISSIONS:
        ancien = Profil.objects.filter(code=ANCIENS.get(code, "")).first()
        if ancien and not Profil.objects.filter(code=code).exists():      # les agents et les droits réglés suivent
            ancien.code, ancien.nom = code, f"Mission – {libelle}"
            ancien.save()
            missions[code] = ancien
            continue
        missions[code], cree = Profil.objects.get_or_create(code=code, defaults={'nom': f"Mission – {libelle}"})
        if cree:
            missions[code].capacites.set(Capacite.objects.filter(code__in=capacites))

    def confier(code, agents):
        for agent in agents:
            agent.profils.add(missions[code])

    confier("MISSION_AV_PILOTE", User.objects.filter(profils__code__in=CADRES_MDS).distinct())
    social = Profil.objects.filter(code="MDS_AGENTS_SOCIAUX").first()
    if social is None:
        return
    agents = User.objects.filter(profils=social)
    confier("MISSION_AV", agents)
    if social.capacites.filter(code="ip_evaluer").exists():
        confier("MISSION_IP", agents)
    if social.capacites.filter(code="ase_referent").exists():
        Mesure = apps.get_model('protection_enfance', 'MesureProtection')
        Demande = apps.get_model('protection_enfance', 'DemandeJeuneMajeur')
        for type_mesure, code in PAR_TYPE.items():
            confier(code, agents.filter(pk__in=Mesure.objects.filter(
                type_mesure=type_mesure, referent__isnull=False).values('referent')))
        for champ in ('referent', 'cree_par'):
            confier("MISSION_JEUNES_MAJEURS", agents.filter(
                pk__in=Demande.objects.filter(**{f'{champ}__isnull': False}).values(champ)))
    social.capacites.remove(*Capacite.objects.filter(code__in=["ip_evaluer", "ase_referent"]))


class Migration(migrations.Migration):
    dependencies = [('core', '0013_services_locaux'), ('protection_enfance', '0011_etapes_pupille')]
    operations = [migrations.RunPython(installer, migrations.RunPython.noop)]
