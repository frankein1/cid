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

# protection_enfance/integrations/calendriers.py

class IntegrationCalendrier:
    """Interface unifiée avec les calendriers"""
    
    def planifier_reunion_automatique(self, type_reunion, participants, date_proposee=None):
        """Planifie une réunion avec tous les participants"""
        
        # Création de la réunion dans notre base
        reunion = Reunion.objects.create(
            type=type_reunion,
            date_proposee=date_proposee or timezone.now() + timedelta(days=7),
            statut='PLANIFIEE'
        )
        reunion.participants.set(participants)
        
        # Création des événements calendrier
        for participant in participants:
            if hasattr(participant, 'email') and participant.email:
                self._creer_evenement_calendrier_participant(reunion, participant)
        
        # Envoi des invitations
        self._envoyer_invitations(reunion)
        
        return reunion
    
    def _creer_evenement_calendrier_participant(self, reunion, participant):
        """Crée l'événement dans le calendrier du participant"""
        
        # Intégration Outlook via Microsoft Graph
        if participant.preferences.get('calendrier_outlook'):
            self._creer_evenement_outlook(reunion, participant)
        
        # Intégration iCal pour autres calendriers
        self._generer_invitation_ical(reunion, participant)
    
    def synchroniser_calendriers(self):
        """Synchronisation bidirectionnelle avec les calendriers"""
        # À implémenter selon les APIs disponibles
        pass
