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

# protection_enfance/informations_preoccupantes/integrations/parquet.py
class ServiceTransmissionParquet:
    """
    Classe responsable d'orchestrer la transmission au Parquet.
    L'implémentation réelle dépendra des canaux (email sécurisé, API, suivi).
    """

    def transmettre_parquet(self, information_preoccupante, motif_urgence):
        """
        Doit lever une exception si la transmission échoue.
        Ex : envoyer email sécurisé / API selon procédure locale.
        """
        # Exemple : préparation des données
        payload = {
            'numero': information_preoccupante.numero,
            'nom_enfant': information_preoccupante.enfant_nom,
            'date_creation': str(information_preoccupante.date_creation),
            'motif': motif_urgence,
            'description': information_preoccupante.description[:5000],
        }
        # Ici : implémenter l'envoi (SMTP sécurisé, API, etc.)
        # raise Exception("Échec connexion API Parquet") en cas d'erreur
        # Sinon retourner True
        return True
