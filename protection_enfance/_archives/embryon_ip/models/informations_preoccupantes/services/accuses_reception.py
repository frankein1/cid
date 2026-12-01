# =============================================================================
# CID - Application web pour les Maisons départementales de la solidarité
# Copyright (C) 2026 Frederic COTTA
# Assistance technique : IA
#
# SPDX-License-Identifier: AGPL-3.0-or-later
#
# Ce programme est un logiciel libre : vous pouvez le redistribuer et/ou le
# modifier selon les termes de la Licence Publique Générale Affero GNU publiée
# par la Free Software Foundation, soit la version 3 de la licence, soit (à
# votre gré) toute version ultérieure.
#
# Ce programme est distribué dans l'espoir qu'il sera utile, mais SANS AUCUNE
# GARANTIE. Voir le fichier LICENCE.md ou <https://gnu.org> pour
# plus de détails.
# =============================================================================

# =============================================================================
# © AGPL3 - CID - Developpeur : Frederic COTTA
# Assistance technique: l'IA
# Interdiction de réutilisation commerciale
# =============================================================================

# protection_enfance/informations_preoccupantes/services/accuses_reception.py

class ServiceAccusesReception:
    """Gestion des accusés de réception sous 24h"""
    
    def envoyer_accuse_reception(self, information_preoccupante):
        """Envoie l'accusé de réception sous 24h"""
        
        if information_preoccupante.date_accuse_reception:
            return  # Déjà envoyé
        
        # Générer l'accusé de réception
        template_data = {
            'numero_ip': information_preoccupante.numero_signalement,
            'date_reception': information_preoccupante.date_reception,
            'mineur_nom': information_preoccupante.mineur.nom_complet,
            'crip_contact': "04 13 31 80 80 - crip@departement13.fr",
        }
        
        # Utiliser le moteur d'édition
        from editions.services import GenerateurDocuments
        accusé = GenerateurDocuments.generer_document(
            'accuse_reception_ip',
            template_data
        )
        
        # Envoyer par email si signalant professionnel
        if information_preoccupante.signalant_email:
            self._envoyer_email_accuse(information_preoccupante, accusé)
        
        information_preoccupante.date_accuse_reception = timezone.now()
        information_preoccupante.save()
