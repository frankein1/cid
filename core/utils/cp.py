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

"""
Utilitaire pour la gestion des codes postaux français
Fichier : core/utils/cp.py - VERSION AVEC API GOUVERNEMENTALE

Utilise l'API geo.api.gouv.fr (gratuite, sans clé API)
Les réponses sont gardées en mémoire ; si l'API ne répond pas, la ville reste à saisir
"""

import requests
from functools import lru_cache
from typing import Optional, Dict, List


# Cache local des réponses de l'API
CACHE_LOCAL: Dict[str, str] = {}  # rempli au fil des réponses de l'API (aucune liste propre à un Département)


@lru_cache(maxsize=1000)
def get_ville_from_api(code_postal: str) -> Optional[str]:
    """
    Récupère la ville depuis l'API gouvernementale
    Résultat mis en cache automatiquement
    
    Args:
        code_postal: Code postal à rechercher
        
    Returns:
        Nom de la ville ou None si non trouvé
    """
    try:
        url = f"https://geo.api.gouv.fr/communes?codePostal={code_postal}&fields=nom,codesPostaux"
        response = requests.get(url, timeout=3)
        
        if response.status_code == 200:
            data = response.json()
            if data:
                # Retourner le nom de la première commune
                return data[0]['nom']
    except Exception as e:
        # En cas d'erreur réseau, on passe au fallback
        print(f"Erreur API geo.gouv.fr: {e}")
    
    return None


def get_ville_from_cp(code_postal: str) -> str:
    """
    Récupère la ville correspondant à un code postal
    
    Stratégie:
    1. Vérifier le cache local (rapide)
    2. Interroger l'API gouvernementale (complet)
    3. Retourner vide si rien trouvé
    
    Args:
        code_postal: Code postal à rechercher (5 chiffres)
    
    Returns:
        Nom de la ville ou chaîne vide
    
    Exemple:
        >>> get_ville_from_cp("69001")
        'Lyon'
    """
    if not code_postal or not isinstance(code_postal, str):
        return ""
    
    # Nettoyer le code postal
    code_postal = code_postal.strip()
    
    # Vérifier format
    if len(code_postal) != 5 or not code_postal.isdigit():
        return ""
    
    # 1. Vérifier le cache local (instantané)
    if code_postal in CACHE_LOCAL:
        return CACHE_LOCAL[code_postal]
    
    # 2. Interroger l'API (avec cache LRU)
    ville = get_ville_from_api(code_postal)
    if ville:
        # Ajouter au cache local pour les prochaines fois
        CACHE_LOCAL[code_postal] = ville
        return ville
    
    # 3. Pas trouvé
    return ""


def valider_code_postal(code_postal: str) -> bool:
    """
    Valide qu'un code postal existe
    
    Args:
        code_postal: Code postal à valider
    
    Returns:
        True si le code postal existe
    """
    if not code_postal or not isinstance(code_postal, str):
        return False
    
    code_postal = code_postal.strip()
    
    if len(code_postal) != 5 or not code_postal.isdigit():
        return False
    
    # Essayer de récupérer la ville
    return bool(get_ville_from_cp(code_postal))


def get_departement(code_postal: str) -> str:
    """
    Extrait le numéro de département d'un code postal
    
    Args:
        code_postal: Code postal
    
    Returns:
        Numéro de département (2 premiers chiffres)
    """
    if not code_postal or len(code_postal) < 2:
        return ""
    
    return code_postal[:2]


def rechercher_communes_par_nom(nom: str, limit: int = 10) -> List[Dict[str, str]]:
    """
    Recherche des communes par nom via l'API
    
    Args:
        nom: Nom de la commune à rechercher
        limit: Nombre maximum de résultats
    
    Returns:
        Liste de dictionnaires {nom, code_postal}
    """
    if not nom or len(nom) < 2:
        return []
    
    try:
        url = f"https://geo.api.gouv.fr/communes?nom={nom}&fields=nom,codesPostaux&limit={limit}"
        response = requests.get(url, timeout=3)
        
        if response.status_code == 200:
            data = response.json()
            
            # Formater les résultats
            resultats = []
            for commune in data:
                nom_commune = commune.get('nom', '')
                codes_postaux = commune.get('codesPostaux', [])
                
                for cp in codes_postaux:
                    resultats.append({
                        'nom': nom_commune,
                        'code_postal': cp
                    })
            
            return resultats
    except Exception as e:
        print(f"Erreur recherche commune: {e}")
    
    return []


def vider_cache():
    """
    Vide le cache LRU de l'API
    Utile pour forcer le rafraîchissement des données
    """
    get_ville_from_api.cache_clear()


def get_statistiques_cache() -> Dict:
    """
    Retourne des statistiques sur le cache
    """
    info = get_ville_from_api.cache_info()
    return {
        'cache_hits': info.hits,
        'cache_misses': info.misses,
        'taille_cache': info.currsize,
        'taille_max_cache': info.maxsize,
        'cache_local_size': len(CACHE_LOCAL),
    }


# ============================================================================
# TESTS
# ============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("TEST DE L'API GEO.GOUV.FR")
    print("=" * 60)
    
    # Tests
    tests = [
        "75001",  # Paris 1er
        "69001",  # Lyon 1er
        "99999",  # N'existe pas
    ]
    
    for cp in tests:
        ville = get_ville_from_cp(cp)
        print(f"CP {cp} → {ville if ville else '❌ Non trouvé'}")
    
    print("\n" + "=" * 60)
    print("RECHERCHE PAR NOM")
    print("=" * 60)
    
    resultats = rechercher_communes_par_nom("Lyon", limit=5)
    for r in resultats:
        print(f"  {r['code_postal']} - {r['nom']}")
    
    print("\n" + "=" * 60)
    print("STATISTIQUES DU CACHE")
    print("=" * 60)
    
    stats = get_statistiques_cache()
    for key, value in stats.items():
        print(f"  {key}: {value}")
        
def get_villes_multiples(code_postal: str) -> List[str]:
    """
    Récupère TOUTES les villes correspondant à un code postal.
    Utile pour les CP qui couvrent plusieurs communes.
    """
    if not code_postal or not isinstance(code_postal, str):
        return []
    
    code_postal = code_postal.strip()
    
    try:
        url = f"https://geo.api.gouv.fr/communes?codePostal={code_postal}&fields=nom"
        response = requests.get(url, timeout=3)
        if response.status_code == 200:
            data = response.json()
            # On extrait juste les noms des communes
            return [commune['nom'] for commune in data]
    except Exception as e:
        print(f"Erreur API villes multiples: {e}")
    
    # Fallback sur la fonction simple si l'API échoue
    ville_unique = get_ville_from_cp(code_postal)
    return [ville_unique] if ville_unique else []
