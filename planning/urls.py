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

# planning/urls.py
"""
URLs pour le module planning
VERSION COMPLÈTE avec accueil et exports
"""

from django.urls import path
from . import views, views_agenda, views_mon_planning, views_permanences_jour, views_referent

app_name = 'planning'

from . import views_ateliers  # noqa: E402

urlpatterns = [
    # Ateliers collectifs
    path('ateliers/', views_ateliers.ateliers_liste, name='ateliers'),
    path('ateliers/seance/nouvelle/', views_ateliers.seance_form, name='seance_atelier_nouvelle'),
    path('ateliers/seance/<int:pk>/', views_ateliers.seance_detail, name='seance_atelier'),
    path('ateliers/seance/<int:pk>/modifier/', views_ateliers.seance_form, name='seance_atelier_modifier'),
    path('ateliers/seance/<int:pk>/action/', views_ateliers.seance_action, name='seance_atelier_action'),
    path('ateliers/seance/<int:pk>/emargement.<str:format>', views_ateliers.seance_export, name='seance_atelier_export'),
    # ==========================
    # CALENDRIER PRINCIPAL
    # ==========================
    path('calendrier/<int:beneficiaire_id>/', views.calendrier_rdv, name='calendrier_rdv'),    
    path('api/creneaux/', views.api_creneaux, name='api_creneaux'),
    # Agenda unifié
    path('api/agenda/', views_agenda.api_agenda, name='api_agenda'),
    path('rdv/nouveau/', views_agenda.nouveau_rdv, name='nouveau_rdv'),
    path('rdv/<int:creneau_id>/issue/', views_agenda.issue_rdv, name='issue_rdv'),
    path('api/premiere-fois/', views_agenda.api_premiere_fois, name='api_premiere_fois'),
    path('reunion/nouvelle/', views_agenda.nouvelle_reunion, name='nouvelle_reunion'),
    path('statistiques/', views_agenda.statistiques, name='statistiques'),
    path('rdv/<int:creneau_id>/invitation/', views_agenda.invitation_partenaire, name='invitation_partenaire'),
    path('rdv/<int:creneau_id>/invitation/<int:partenaire_id>.ics', views_agenda.invitation_ics, name='invitation_ics'),
    path('rdv/<int:creneau_id>/invitation.eml', views_agenda.invitation_eml, name='invitation_eml'),
    path('', views.calendrier_rdv, name='calendrier_rdv'),
    
    # ==========================
    # GESTION DES CRÉNEAUX
    # ==========================
    path('reserver/<int:creneau_id>/<int:beneficiaire_id>/', views.reserver_rdv, name='reserver_rdv'),
    path('reserver/<int:creneau_id>/', views.reserver_rdv, name='reserver_rdv_simple'),
    path('annuler/<int:creneau_id>/', views.annuler_rdv, name='annuler_rdv'),
    path('generer/', views.generer_creneaux, name='generer_creneaux'),
    
    # ==========================
    # JOURS BLOQUÉS
    # ==========================
    path('bloquer-jour/', views.ajouter_jour_bloque, name='ajouter_jour_bloque'),
    
    # ==========================
    # PLANNING ACCUEIL (NOUVEAU)
    # ==========================
    path('accueil/', views.planning_accueil_jour, name='planning_accueil_jour'),
    path('mon-planning/', views_mon_planning.mon_planning, name='mon_planning'),
    path('permanences-du-jour/', views_permanences_jour.permanences_du_jour, name='permanences_du_jour'),
    path('permanences-du-jour/<str:date_str>/', views_permanences_jour.permanences_du_jour, name='permanences_du_jour_date'),
    path('permanences-du-jour/<str:date_str>/pdf/', views_permanences_jour.permanences_du_jour_pdf, name='permanences_du_jour_pdf'),
    path('permanences-du-jour/<str:date_str>/mail/', views_permanences_jour.permanences_du_jour_mail, name='permanences_du_jour_mail'),
    path('accueil/<str:date_str>/', views.planning_accueil_jour, name='planning_accueil_jour_date'),
    path('accueil/semaine/', views.planning_accueil_semaine, name='planning_accueil_semaine'),
    path('accueil/semaine/<str:date_str>/', views.planning_accueil_semaine, name='planning_accueil_semaine_date'),
    path('permanences/externes/', views.gerer_permanences_externes, name='gerer_permanences_externes'),
    path('permanences/externes/supprimer/<int:pk>/', views.supprimer_permanence_externe, name='supprimer_permanence_externe'),
    path('creer-rdv/<int:beneficiaire_id>/', views.creer_rdv_depuis_beneficiaire, name='creer_rdv_depuis_beneficiaire'),
    path('choisir-creneau/<int:beneficiaire_id>/', views.choisir_creneau, name='choisir_creneau'),
    # Référent social : file du cadre, absences longues, astreintes (planning/referent.py)
    path('referent/', views_referent.page_cadre, name='referent_cadre'),
    path('referent/demande/<int:pk>/', views_referent.decider, name='referent_decider'),
    path('referent/absence/', views_referent.absence_ajouter, name='referent_absence'),
    path('referent/absence/<int:pk>/fin/', views_referent.absence_terminer, name='referent_absence_fin'),
    path('referent/astreinte/', views_referent.astreinte_ajouter, name='referent_astreinte'),
    path('referent/astreinte/<int:pk>/supprimer/', views_referent.astreinte_supprimer, name='referent_astreinte_suppr'),
    path('referent/transmettre/<int:beneficiaire_id>/', views_referent.transmettre_cadre, name='transmettre_cadre'),

    
    # ==========================
    # EXPORTS OUTLOOK (NOUVEAU)
    # ==========================
    path('export/ical/', views.export_planning_ical, name='export_ical'),
    path('export/agent/<int:agent_id>/outlook/', views.exporter_planning_agent_outlook, name='export_agent_outlook'),
    path('export/mes-permanences/ics/', views.exporter_mes_permanences_ics, name='export_mes_permanences_ics'),
    
    # ==========================
    # IMPRESSION PDF (NOUVEAU)
    # ==========================
    path('imprimer/<str:date_str>/pdf/', views.imprimer_planning_jour_pdf, name='imprimer_planning_pdf'),


    # ==========================
    # recherche beneficiaire
    # ==========================
    path('api/recherche-beneficiaire/', views.api_recherche_beneficiaire, name='api_recherche_beneficiaire'),
    path('api/famille/<int:beneficiaire_id>/', views.api_famille_beneficiaire, name='api_famille_beneficiaire'),

    
    # ==========================
    # FUTURE: SYNC MICROSOFT GRAPH
    # ==========================
    # path('sync/outlook/auth/', views.outlook_auth, name='outlook_auth'),
    # path('sync/outlook/callback/', views.outlook_callback, name='outlook_callback'),
    # path('sync/outlook/sync/', views.outlook_sync, name='outlook_sync'),
]
