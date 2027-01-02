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

"""
ged/utils.py - VERSION CONVERTIE CID 2026
Moteur de filtrage et de validation des droits GED
"""

from django.core.exceptions import PermissionDenied

def check_document_permission(user, document, action='view'):
    """
    Vérifie les permissions CORE-compatible sur un document.
    Centralise les appels aux méthodes de sécurité du modèle.
    """
    perms = {
        'view': document.peut_etre_vu_par,
        'edit': document.peut_etre_modifie_par,
        'delete': document.peut_etre_modifie_par,
        'validate': lambda u: u.a_la_capacite('peut_valider'),
    }

    check_func = perms.get(action)
    
    # Si l'action est validation et que la méthode n'existe pas, on check la capacité CORE
    if action == 'validate' and not check_func:
        if not user.a_la_capacite('peut_valider'):
            raise PermissionDenied("Vous n'avez pas la capacité de validation.")
        return True

    if check_func and not check_func(user):
        raise PermissionDenied(f"Action '{action}' non autorisée sur ce document.")
    
    return True

def get_documents_for_user(user):
    """Documents que l'agent peut lire, hors pièces des IP, relations usagers et messages (règles : ged/droits.py)."""
    from .droits import documents_visibles
    return documents_visibles(user)


# =============================================================================
# RUBRIQUES D'AFFICHAGE DU DOSSIER USAGER
# Les 8 catégories GED restent en base ; on les regroupe seulement à l'affichage.
# =============================================================================

RUBRIQUES = ["Identité", "Logement", "Aides accordées", "RSA", "Divers"]

# Types rangés dans une rubrique précise, quelle que soit leur catégorie
RUBRIQUE_PAR_TYPE = {
    "AFASE_DECISION": "Aides accordées",
    "CAP_REMISE": "Aides accordées",
    "CER_RSA": "RSA",
    "DECISION_RSA": "RSA",
    "JUSTIF_DOM": "Logement",
    "ATTEST_SECU": "Identité",
}

RUBRIQUE_PAR_CATEGORIE = {
    "identite": "Identité",
    "logement": "Logement",
    "contrat RSA": "RSA",
}


def rubrique_document(doc):
    """Rubrique d'affichage d'un document GED (par type, puis par catégorie ; sinon Divers)."""
    type_doc = doc.type_document
    if type_doc is None:
        return "Divers"
    if type_doc.code in RUBRIQUE_PAR_TYPE:
        return RUBRIQUE_PAR_TYPE[type_doc.code]
    return RUBRIQUE_PAR_CATEGORIE.get(type_doc.categorie, "Divers")


def grouper_par_rubrique(documents):
    """Liste ordonnée de (rubrique, [documents]) ; les rubriques vides sont conservées."""
    groupes = {r: [] for r in RUBRIQUES}
    for doc in documents:
        groupes[rubrique_document(doc)].append(doc)
    return list(groupes.items())
