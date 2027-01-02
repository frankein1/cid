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

# ged/storage.py - Version 100% compatible Render
# NE nécessite PAS seaweedfs-bin, SEULEMENT requests

import os
import uuid
import requests
from django.core.files.storage import Storage
from django.utils.deconstruct import deconstructible
from django.conf import settings
from django.core.files.base import ContentFile
import logging

from . import chiffrement


def _dossier_temporaire():
    """Dossier du stockage temporaire (réglable pour les tests)."""
    return getattr(settings, 'GED_DOSSIER_TEMPORAIRE', '/tmp/ged_docs')


logger = logging.getLogger(__name__)


class StockageIndisponible(IOError):
    """SeaweedFS n'a pas enregistré le fichier : le dépôt est refusé. Le texte s'affiche à l'agent."""

    def __init__(self, message="Document refusé : le stockage des documents ne répond pas. "
                               "Le fichier n'a pas été enregistré. Réessayez dans quelques minutes."):
        super().__init__(message)


def texte_echec(erreur, defaut):
    """Message pour l'agent : celui du stockage indisponible, sinon le texte propre à l'écran."""
    return str(erreur) if isinstance(erreur, StockageIndisponible) else defaut


def is_render_environment():
    """Détecte Render sans ambiguïté"""
    return os.environ.get('RENDER') is not None

def pcloud_configure():
    """pCloud est actif dès que ses identifiants sont dans l'environnement."""
    return bool(os.environ.get('PCLOUD_USER') and os.environ.get('PCLOUD_PASSWORD'))


PCLOUD_PREFIX = "pc_"   # tous les identifiants de fichiers pCloud commencent ainsi


def _sans_guillemets(valeur):
    """Retire les guillemets entourant une valeur copiée-collée dans Render ("..." ou '...')."""
    if len(valeur) >= 2 and valeur[0] == valeur[-1] and valeur[0] in "\"'":
        return valeur[1:-1]
    return valeur


def _identifiants_pcloud():
    """
    Identifiants WebDAV, encodés en UTF-8 comme le fait un navigateur.
    Sans cela, requests les encode en latin-1 : un mot de passe avec accent
    ou caractère spécial (é, ç, €...) est alors refusé par pCloud (HTTP 401).
    """
    utilisateur = _sans_guillemets(os.environ['PCLOUD_USER'].strip())
    mot_de_passe = _sans_guillemets(os.environ['PCLOUD_PASSWORD'].strip('\r\n'))
    return (utilisateur.encode('utf-8'), mot_de_passe.encode('utf-8'))


@deconstructible
class SeaweedFSStorage(Storage):
    """
    Stockage UNIQUE de la GED. Trois modes, par ordre de priorité :
      1. pCloud (WebDAV)  : démonstration seulement, si PCLOUD_USER et PCLOUD_PASSWORD sont définis
      2. temporaire /tmp  : sur Render sans pCloud, ou si GED_STOCKAGE_TEMPORAIRE=1 (essai local, tests) ;
                            fichiers perdus au redémarrage
      3. SeaweedFS        : production (serveurs de la collectivité) ; voir docs/SECURITE.md.
                            S'il ne répond pas, le dépôt est refusé (StockageIndisponible), jamais écrit ailleurs.
    """

    _pcloud_dossier_pret = False   # le dossier n'est créé qu'une fois par processus

    def __init__(self, master_url=None, filer_url=None, volume_url=None):
        self.master_url = master_url or getattr(settings, 'SEAWEEDFS_MASTER_URL', 'http://localhost:9333')
        self.filer_url = filer_url or getattr(settings, 'SEAWEEDFS_FILER_URL', 'http://localhost:8888')
        self.volume_url = volume_url or getattr(settings, 'SEAWEEDFS_VOLUME_URL', 'http://localhost:8080')

        # Toujours prêt pour relire d'anciens fichiers temporaires
        self.temp_dir = _dossier_temporaire()

        # --- MODE pCloud (prioritaire) ---
        self.use_pcloud = pcloud_configure()
        if self.use_pcloud:
            self.pcloud_url = os.environ.get('PCLOUD_WEBDAV_URL', 'https://ewebdav.pcloud.com').rstrip('/')
            self.pcloud_dossier = os.environ.get('PCLOUD_FOLDER', 'CID_GED').strip('/')
            self.pcloud_auth = _identifiants_pcloud()
            self.use_temporary = False
            return

        # --- MODE temporaire : Render sans pCloud, ou demandé explicitement ---
        self.use_temporary = is_render_environment() or getattr(settings, 'GED_STOCKAGE_TEMPORAIRE', False)

        if self.use_temporary:
            self.temp_dir = _dossier_temporaire()
            os.makedirs(self.temp_dir, exist_ok=True)
            logger.info(f"📁 Stockage TEMPORAIRE activé: {self.temp_dir}")
        else:
            logger.info(f"🌿 Stockage SeaweedFS: {self.master_url}")
    
    # ==================== CŒUR DU STOCKAGE ====================
    
    def _save(self, name, content):
        """Sauvegarde un fichier, retourne un FID (chiffré au préalable si une clé est configurée)."""
        content = self._chiffrer(name, content)
        if self.use_pcloud:
            return self._save_pcloud(name, content)
        if self.use_temporary:
            return self._save_temporary(name, content)
        # Aucun repli : un fichier écrit ailleurs ne serait plus retrouvé une fois SeaweedFS revenu
        return self._save_seaweedfs(name, content)
    
    def _save_temporary(self, name, content):
        """Sauvegarde temporaire (pour Render)"""
        fid = f"{uuid.uuid4().hex[:8]},{uuid.uuid4().hex[:8]}"
        safe_name = f"{fid.replace(',', '_')}_{name.replace('/', '_')}"
        path = os.path.join(self.temp_dir, safe_name)
        
        # Écrire le fichier
        if hasattr(content, 'chunks'):
            with open(path, 'wb') as f:
                for chunk in content.chunks():
                    f.write(chunk)
        elif hasattr(content, 'read'):
            with open(path, 'wb') as f:
                f.write(content.read())
        else:
            with open(path, 'wb') as f:
                f.write(content)
        
        logger.info(f"📄 [TEMP] {name} → {fid}")
        return fid
    
    def _save_seaweedfs(self, name, content):
        """Envoie le fichier à SeaweedFS ; lève StockageIndisponible si l'envoi n'aboutit pas."""
        try:
            response = requests.get(f"{self.master_url}/dir/assign", timeout=5)
            response.raise_for_status()
            assignment = response.json()
            
            files = {'file': content}
            upload_response = requests.post(
                f"{self.volume_url}/{assignment['fid']}", 
                files=files, 
                timeout=10
            )
            upload_response.raise_for_status()
            
            logger.info(f"✅ [SeaweedFS] {name} → {assignment['fid']}")
            return assignment['fid']
            
        except (requests.exceptions.RequestException, KeyError, ValueError) as e:
            logger.error(f"❌ Erreur SeaweedFS, dépôt refusé : {e!r}")
            raise StockageIndisponible() from e
    
    def open(self, name, mode='rb'):
        """Ouvre un fichier par son FID ; il est rendu EN CLAIR (déchiffré s'il était chiffré)."""
        fid = name

        if fid.startswith(PCLOUD_PREFIX):
            fichier = self._open_pcloud(fid)
        elif self.use_temporary or self.use_pcloud:
            fichier = self._open_temporary(fid)
        else:
            fichier = self._open_seaweedfs(fid)
        return ContentFile(chiffrement.dechiffrer(fichier.read()), name=fid)

    def open_brut(self, fid):
        """Contenu tel qu'il est stocké (chiffré ou non) : pour la commande chiffrer_ged et les contrôles."""
        if fid.startswith(PCLOUD_PREFIX):
            return self._open_pcloud(fid).read()
        if self.use_temporary or self.use_pcloud:
            return self._open_temporary(fid).read()
        return self._open_seaweedfs(fid).read()

    _alerte_clair = False

    def _chiffrer(self, name, content):
        if hasattr(content, 'seek'):
            content.seek(0)
        if hasattr(content, 'chunks'):
            donnees = b''.join(content.chunks())
        elif hasattr(content, 'read'):
            donnees = content.read()
        else:
            donnees = content
        g = chiffrement.gestionnaire()
        if not g.actif:
            if not SeaweedFSStorage._alerte_clair:
                logger.warning("⚠️ GED : aucune clé de chiffrement configurée, fichiers stockés EN CLAIR")
                SeaweedFSStorage._alerte_clair = True
            return ContentFile(donnees, name=name)
        # Jamais de repli en clair si le chiffrement échoue : l'erreur remonte, le fichier n'est pas déposé
        return ContentFile(chiffrement.chiffrer(donnees, g), name=name)
    
    def _open_temporary(self, fid):
        """Ouvre depuis le stockage temporaire"""
        import glob
        pattern = f"*{fid.replace(',', '_')}*"
        matches = glob.glob(os.path.join(self.temp_dir, pattern))
        
        if matches:
            with open(matches[0], 'rb') as f:
                return ContentFile(f.read(), name=fid)
        raise FileNotFoundError(f"Fichier {fid} non trouvé")
    
    def _open_seaweedfs(self, fid):
        """Votre code REST original"""
        try:
            response = requests.get(f"{self.volume_url}/{fid}", stream=True, timeout=5)
            response.raise_for_status()
            return ContentFile(response.content, name=fid)
        except requests.exceptions.RequestException as e:
            logger.error(f"Fichier {fid} introuvable: {e}")
            raise Exception("Erreur de lecture.")
    
    def exists(self, name):
        fid = name
        if fid.startswith(PCLOUD_PREFIX):
            return self._exists_pcloud(fid)
        if self.use_pcloud:
            return False   # nom de fichier brut : l'identifiant pCloud sera de toute façon unique
        if self.use_temporary:
            import glob
            pattern = f"*{fid.replace(',', '_')}*"
            matches = glob.glob(os.path.join(self.temp_dir, pattern))
            return len(matches) > 0
        else:
            try:
                response = requests.head(f"{self.volume_url}/{fid}", timeout=3)
                return response.status_code == 200
            except:
                return False
    
    def delete(self, name):
        fid = name
        if fid.startswith(PCLOUD_PREFIX):
            return self._delete_pcloud(fid)
        if self.use_temporary or self.use_pcloud:
            import glob
            pattern = f"*{fid.replace(',', '_')}*"
            matches = glob.glob(os.path.join(self.temp_dir, pattern))
            for path in matches:
                os.remove(path)
            return bool(matches)
        else:
            try:
                response = requests.delete(f"{self.volume_url}/{fid}", timeout=5)
                return response.status_code == 200
            except:
                return False
    
    def url(self, name):
        fid = name
        if fid.startswith(PCLOUD_PREFIX):
            return f"/media/ged/{fid}"   # le téléchargement passe toujours par la vue GED (droits vérifiés)
        if self.use_temporary:
            return f"/media/ged/{fid}"  # URL factice pour l'affichage
        else:
            return f"{self.filer_url}/{fid}"
    
    # ==================== INFO POUR DEBUG ====================
    
    def get_mode(self):
        if self.use_pcloud:
            return "pcloud"
        return "temporaire" if self.use_temporary else "seaweedfs"
    
    def get_info(self):
        """Pour debug dans l'admin"""
        if self.use_pcloud:
            return {'mode': 'pcloud', 'url': self.pcloud_url, 'dossier': self.pcloud_dossier}
        if self.use_temporary:
            import glob
            files = glob.glob(os.path.join(self.temp_dir, "*"))
            return {
                'mode': 'temporaire',
                'dossier': self.temp_dir,
                'fichiers': len(files)
            }
        return {'mode': 'seaweedfs', 'url': self.master_url}

    # ==================== MODE pCloud (WebDAV) ====================

    def _pcloud_chemin(self, fid):
        return f"{self.pcloud_url}/{self.pcloud_dossier}/{fid}"

    def _pcloud_verifier(self, r, action):
        """Transforme une réponse WebDAV en erreur lisible (sans jamais afficher le mot de passe)."""
        if r.status_code < 400:
            return
        causes = {
            401: "identifiants refusés : vérifier PCLOUD_USER (adresse e-mail du compte) et PCLOUD_PASSWORD, "
                 "la région du compte (Europe : https://ewebdav.pcloud.com, États-Unis : https://webdav.pcloud.com "
                 "dans PCLOUD_WEBDAV_URL) et que la double authentification est désactivée",
            403: "accès interdit au dossier",
            404: f"dossier « {self.pcloud_dossier} » introuvable (vérifier PCLOUD_FOLDER)",
            409: f"dossier parent absent pour « {self.pcloud_dossier} » (vérifier PCLOUD_FOLDER)",
            507: "espace pCloud plein",
        }
        cause = causes.get(r.status_code, "réponse inattendue du serveur")
        if r.status_code == 401:
            # Aide au diagnostic sans dévoiler le secret : e-mail masqué, longueur du mot de passe
            user = self.pcloud_auth[0].decode('utf-8')
            nom, _, domaine = user.partition('@')
            cause += f" (identifiant reçu : {nom[:2]}***@{domaine or '?'}, {len(user)} caractères)"
            logger.error(f"❌ [pCloud] mot de passe reçu : {len(self.pcloud_auth[1].decode('utf-8'))} caractères")
        logger.error(f"❌ [pCloud] {action} : HTTP {r.status_code} sur {self.pcloud_url}/{self.pcloud_dossier}")
        raise IOError(f"pCloud ({action}, HTTP {r.status_code}) : {cause}")

    def _pcloud_preparer_dossier(self):
        """Crée le dossier de la GED sur pCloud s'il n'existe pas (une fois par processus)."""
        if SeaweedFSStorage._pcloud_dossier_pret:
            return
        r = requests.request(
            "MKCOL", f"{self.pcloud_url}/{self.pcloud_dossier}",
            auth=self.pcloud_auth, timeout=30,
        )
        # 201 = créé, 405 = existe déjà
        if r.status_code not in (201, 405):
            self._pcloud_verifier(r, "création du dossier")
        SeaweedFSStorage._pcloud_dossier_pret = True

    def _save_pcloud(self, name, content):
        """Envoie le fichier sur pCloud, retourne l'identifiant (FID) à conserver en base."""
        self._pcloud_preparer_dossier()

        base = os.path.basename(name).replace(' ', '_')
        fid = f"{PCLOUD_PREFIX}{uuid.uuid4().hex[:16]}_{base}"[:100]

        if hasattr(content, 'seek'):
            content.seek(0)
        if hasattr(content, 'chunks'):
            data = b''.join(content.chunks())
        elif hasattr(content, 'read'):
            data = content.read()
        else:
            data = content

        r = requests.put(self._pcloud_chemin(fid), data=data, auth=self.pcloud_auth, timeout=120)
        self._pcloud_verifier(r, "envoi du fichier")
        logger.info(f"☁️ [pCloud] {name} → {fid}")
        return fid

    def _open_pcloud(self, fid):
        r = requests.get(self._pcloud_chemin(fid), auth=self.pcloud_auth, timeout=120)
        if r.status_code == 404:
            raise FileNotFoundError(f"Fichier {fid} absent de pCloud")
        self._pcloud_verifier(r, "lecture du fichier")
        return ContentFile(r.content, name=fid)

    def _exists_pcloud(self, fid):
        try:
            r = requests.head(self._pcloud_chemin(fid), auth=self.pcloud_auth, timeout=30)
            return r.status_code == 200
        except requests.exceptions.RequestException:
            return False

    def _delete_pcloud(self, fid):
        try:
            r = requests.delete(self._pcloud_chemin(fid), auth=self.pcloud_auth, timeout=30)
            return r.status_code in (200, 204)
        except requests.exceptions.RequestException:
            return False
