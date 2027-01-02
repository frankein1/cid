<!-- docs/SECURITE.md -->
# Sécurité, rôles et conformité RGPD

Ce document fait le point sur les mesures **présentes dans le code**, et sur ce qui reste à la charge de l'organisation qui déploie CID. Il ne remplace ni une analyse de risques, ni une analyse d'impact (AIPD), ni le travail du délégué à la protection des données (DPO).

## Périmètre de la démonstration

Le dépôt et l'instance de démonstration ne contiennent **que des données fictives** (`DONNEES_FICTIVES.md`). Les paramètres par défaut de `cid/settings.py` (`SECRET_KEY` de développement, `DEBUG=True`) ne servent qu'à l'essai local : un déploiement réel les remplace par ses propres valeurs (voir `SECURITY.md`).

## Authentification

- Connexion par identifiant et mot de passe, ou par **ProConnect** (`PROCONNECT.md`).
- `SECRET_KEY` : avec `DEBUG=False`, CID refuse de démarrer avec la clé publique du dépôt.
- Mots de passe : hachage **Argon2** ; les anciens mots de passe (PBKDF2) restent valides et passent en Argon2 à la connexion suivante. Un poivre optionnel (`PASSWORD_PEPPER`) peut être ajouté côté serveur : les mots de passe sont alors hachés en PBKDF2 avec ce poivre, et non en Argon2 ; une politique de mot de passe est appliquée par un middleware (`core/mot_de_passe.py`).

## Rôles et droits

Les droits reposent sur trois niveaux :

1. **Profil** (`core.Profil`) : ensemble de capacités attribué à un agent. Les profils de base sont créés par `python manage.py init_profils`. Les missions (IP, AED, adultes vulnérables…) s'y ajoutent agent par agent : `MISSIONS.md`.
2. **Capacité** (`core.Capacite`) : un droit précis, par exemple `peut_voir`, `peut_lister`, `peut_decider`, `peut_administrer`, ou des capacités par module (`av_piloter`, `av_evaluer` pour les adultes vulnérables).
3. **Rattachement à une MDS** (`mds.UserMDSProfile`) : un agent ne voit que les dossiers des MDS auxquelles il est rattaché. Les règles de rattachement, dont l'accès accordé au CODIR de la MDS de territoire, sont décrites dans `ORGANISATION_MDS.md`.

Les modules à accès restreint (protection de l'enfance, adultes vulnérables, RU) ajoutent leurs propres capacités ; un droit de voir la MDS ne suffit pas à voir ces dossiers.

## Accès aux documents

Code : `ged/droits.py`, seul endroit où ces règles sont écrites. Tests : `ged/tests_droits.py`.

| Qui | Ouvrir | Modifier, remplacer, supprimer |
|---|---|---|
| Référent de l'usager, dans sa MDS actuelle | Oui | Oui, sauf les documents de décision |
| Cadres de la MDS actuelle | Oui | Oui |
| Autres agents de la MDS actuelle | Oui | Non. Si l'usager n'a pas de référent : l'agent qui a déposé le document |
| Agents de l'ancienne MDS, après un changement de site | Oui, pour les documents qui existaient au moment du transfert | Non |
| Agents d'une autre structure | Non, sauf s'ils sont **nommés** : binôme d'une IP en cours, référent d'une situation d'adulte vulnérable en cours, ou « agent autorisé » sur le document (suivi conjoint) | Non |
| Service de contrôle des AFASE | Le PDF de la décision validée par le cadre, une fois le dossier transmis. Jamais les pièces annexes | Non |

- Les **documents de décision** (AFASE, CAP, recours) ne sont modifiables que par les cadres. Dossier archivé : par personne.
- La **confidentialité** s'ajoute : « Nominatif » limite la lecture aux agents autorisés, à l'auteur du dépôt et aux cadres ; « Direction » aux cadres.
- L'inspecteur enfance-famille et la régie centrale ouvrent les pièces des dossiers qu'ils ont à décider ou à payer.
- Le **mail** de transmission au service de contrôle des AFASE contient lui aussi le PDF de la décision seul.
- Le contenu d'un fichier déposé doit correspondre à son extension : une page web renommée en `.pdf` est refusée.

## Traçabilité

- **Journal d'activité** (`JOURNAL_ACTIVITE.md`) : consultations des dossiers, créations, modifications (avec avant / après des champs modifiés) et suppressions sont enregistrées dans `core.AuditLog`, avec l'agent et l'usager concerné.
- Durée de conservation du journal : 12 mois par défaut, réglable (`JOURNAL_DUREE_MOIS`), puis effacement automatique.
- Les modèles héritent de `AuditedMixin` (date de création et de modification, auteur).

## Chiffrement

- Les **documents de la GED** sont chiffrés en AES-256-GCM, avec une clé par fichier (`CHIFFREMENT_GED.md`). La clé maîtresse est confiée à la DSI (variable d'environnement ou gestionnaire de clés). Sans elle, les fichiers ne sont pas lisibles.
- Le transport passe par HTTPS en production (à la charge de l'hébergeur).

## Stockage des documents

| Stockage | Usage | Quand CID le choisit (`ged/storage.py`) |
|---|---|---|
| **SeaweedFS** | **Production** : les documents restent sur les serveurs de la collectivité ou de son hébergeur | Par défaut, hors de Render et sans variable `PCLOUD_*` |
| **pCloud** (WebDAV) | **Démonstration en ligne seulement**, avec des documents fictifs | Dès que `PCLOUD_USER` et `PCLOUD_PASSWORD` sont définis : il passe avant SeaweedFS |
| **Temporaire** (`/tmp/ged_docs`) | Essai local et tests, jamais pour de vrais documents | Sur Render sans pCloud, ou avec `GED_STOCKAGE_TEMPORAIRE=1` |

pCloud est un service commercial extérieur : il ne doit recevoir aucun document réel. **En production, ne jamais définir `PCLOUD_USER` ni `PCLOUD_PASSWORD`**, sinon les documents partent chez pCloud, **ni `GED_STOCKAGE_TEMPORAIRE`**, sinon ils se perdent au redémarrage.

### À savoir avant de mettre SeaweedFS en service

- **Une panne ne fait perdre aucun document.** Si SeaweedFS ne répond pas, le dépôt est refusé et l'agent est prévenu : « Document refusé : le stockage des documents ne répond pas ». Rien n'est écrit ailleurs. Un message avec pièce jointe n'est pas envoyé, et une décision AFASE, dont le PDF doit être archivé, n'est pas enregistrée : l'agent recommence une fois SeaweedFS revenu.
- **Réseau fermé.** CID appelle SeaweedFS sans mot de passe ni jeton. Ses ports (9333, 8080, 8888 par défaut) ne doivent être joignables que depuis le serveur de CID.
- **Panne pendant une lecture.** L'agent voit un message, pas une page d'erreur.
- **Fichiers à effacer.** Un fichier n'est effacé qu'une fois la suppression du document enregistrée dans la base. Si SeaweedFS ne répond pas, l'effacement est noté et réessayé par `python manage.py entretien_ged`, et une fois par jour à la première connexion. La liste est dans *Administration → Fichiers à effacer du stockage*.
- **Une seule adresse.** CID envoie et lit tous les fichiers à l'adresse `SEAWEEDFS_VOLUME_URL`. Avec plusieurs serveurs de volumes, celui de cette adresse doit pouvoir joindre les autres (essai réussi avec deux serveurs, janvier 2027).
- **Copie centrale.** La copie des bases des MDS vers un serveur central se règle dans SeaweedFS, pas dans CID (`INSTALLATION.md`, partie 8). Un effacement fait dans une MDS n'atteint la copie centrale qu'à la copie suivante : en tenir compte pour le RGPD.
- **Chiffrement** : activer la clé maîtresse avant le premier dépôt (`CHIFFREMENT_GED.md`). Sans elle, les fichiers sont rangés en clair.
- **Sauvegardes** : le dossier de données de SeaweedFS se sauvegarde à part de la base, avec un essai de restauration.

Installation et réglages : `INSTALLATION.md`, partie 8. Les tests utilisent le stockage temporaire ; `ged/tests_refus_depot.py` vérifie le refus quand SeaweedFS est arrêté. Un essai à la main, le 1er janvier 2027 avec SeaweedFS 4.60 sur une seule machine, a validé le dépôt, la lecture et la suppression d'un fichier, en clair et chiffré.

## Conservation et RGPD

- Durées de conservation par type de donnée : `RGPD_DUREES.md`.
- Archivage des dossiers inactifs : `RGPD_ARCHIVAGE.md` (proposition, masquage en lecture seule, effacement seulement sur décision d'un administrateur).
- Anonymisation pour copies de travail : `ANONYMISATION.md`.
- Dossier RGPD complémentaire : répertoire `docs/rgpd/`.

## À la charge de l'organisation qui déploie

- Désigner les responsables de traitement et un DPO ; tenir le registre des traitements.
- Réaliser une **AIPD** pour les modules sensibles (protection de l'enfance, adultes vulnérables, RU, RSA).
- Contrats de sous-traitance avec l'hébergeur ; choix de l'hébergement (données de santé et d'action sociale).
- Revue régulière des comptes et des rattachements, et des capacités accordées.
- Sauvegardes et tests de restauration de la base et de la GED.
- Mises à jour de sécurité des dépendances (`requirements.txt`).

## Ce qui n'est pas couvert ici

- Aucun audit de sécurité externe n'a été réalisé à ce jour.
- La couverture de tests et la conformité des modèles aux référentiels métier restent à mesurer et à documenter.
- Les licences des dépendances sont à vérifier avant tout déploiement hors du Département (le projet est sous AGPL v3, voir `LICENCE.md`).
