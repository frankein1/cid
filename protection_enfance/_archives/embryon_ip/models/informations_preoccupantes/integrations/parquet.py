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
