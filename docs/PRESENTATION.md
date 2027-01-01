<!-- docs/PRESENTATION.md -->
# CID — présentation

CID est une application web de gestion des dossiers sociaux numériques, destinée aux agents des structures sociales des Départements (MDS, CMS, CDAS…). Elle réunit le dossier de l'usager, les rendez-vous, les documents et les circuits propres au Département.

La démonstration ne contient que des données fictives (voir `DONNEES_FICTIVES.md`).

## Modules

- **Fiche usager** : identité, foyer et liens familiaux, points d'attention, documents (GED), messages, historique.
- **Agenda** : permanences, visites à domicile, réunions, rendez-vous hors permanence. Les horaires se saisissent en 24 h, par pas de 10 minutes. Les rendez-vous à la MDS se prennent aux heures d'ouverture (9 h - 12 h, 13 h 30 - 17 h) ; hors de ces heures, le lieu est un autre lieu (domicile, tiers lieu).
  - **Salles de réception** : une salle est réservée sur l'horaire du rendez-vous, avec une marge de 30 minutes après un rendez-vous hors permanence. Une permanence a priorité sur les rendez-vous hors permanence. La salle n'apparaît pas sur les courriers.
  - **Lieu d'un rendez-vous** : un mémo (MDS, domicile ou autre). Le courrier de convocation reprend ce mémo.
  - **Mon planning** : les rendez-vous de l'agent sur les 14 prochains jours, co-interventions comprises.
  - **Permanences du jour** : vue de l'accueil (venu, absent), impression PDF et envoi par mail à la demande.
- **Relation usager** : demandes, traitement, rendez-vous posé dans l'agenda, courrier de convocation (un courrier ne part jamais sans rendez-vous).
- **Aides financières (AFASE)** : demande, contrôle, inspecteur, régie. Les destinataires de l'UAGAF se gèrent par fichier CSV dans l'administration.
- **Logement** : FSL au règlement paramétrable (`LOGEMENT_FSL.md`), expulsions (convocations liées à un rendez-vous, avec réservation de salle), logement indigne (visites), DALO (cerfa), commission des publics prioritaires (`LOGEMENT_COPP.md`), ASELL (`LOGEMENT_ASELL.md`), hébergement d'urgence (`LOGEMENT_HEBERGEMENT.md`).
- **Adultes vulnérables** : suivi des situations d'adultes vulnérables.
- **Protection de l'enfance** : informations préoccupantes (auditions, convocations liées à l'agenda), avec accès réservés ; mesures de protection (AED, TISF, AEMO, accueils et placements) avec leurs échéances (`ENFANCE_MESURES.md`) ; jeunes majeurs, agrément des assistants familiaux, adoption et pupilles (`ENFANCE_DOSSIERS.md`), sur des règles légales verrouillées et référencées (`ENFANCE_REGLES.md`). Les anciennes ébauches ASE et IP sont archivées dans le dépôt (non chargées).
- **RSA – Insertion** (`INSERTION.md`) : contrats, prescriptions, commission de réorientation, file active et statistiques.
- **Modèles de courriers** (`MODELES_COURRIERS.md`).
- **Organisation du Département** : structures, services, missions et agents, saisis à l'écran ou par un classeur Excel (`CLASSEUR_DEPARTEMENT.md`) ; agents par CSV (`IMPORT_AGENTS.md`) ; missions cochées agent par agent (`MISSIONS.md`).
- **Simulation des droits** (`SIMULATION_DROITS.md`) : RSA, prime d'activité, aide au logement, prestations familiales, estimés avec OpenFisca à partir du foyer de la fiche, sans ressaisie ni envoi de données à l'extérieur.

## Protection des données

- **Journal d'activité** (`JOURNAL_ACTIVITE.md`) : qui a consulté, modifié ou exporté un dossier ; conservé 12 mois.
- **Archivage RGPD** (`RGPD_ARCHIVAGE.md`) : dossiers inactifs depuis 3 ans proposés à l'archivage (jamais les dossiers IP ou enfance), masqués et en lecture seule, effacés seulement sur décision d'un administrateur.
- **Chiffrement des documents** (`CHIFFREMENT_GED.md`) : chaque fichier de la GED est chiffré (AES-256-GCM, une clé par fichier) ; la clé maîtresse est confiée à la DSI (variable d'environnement ou gestionnaire de clés OpenBao / Vault). Désactivé sur la démo.
- **Stockage des documents** (`SECURITE.md`) : SeaweedFS en production, sur les serveurs de la collectivité ; pCloud pour la démonstration seulement.

## Échanges avec d'autres services

| Service | État |
|---|---|
| API Particulier (situation CAF/MSA, France Travail) | en service sur le bac à sable (données fictives) |
| **OpenFisca** (moteur de calcul de l'État) | intégré, calcul sur le serveur CID ; à installer à part (`SIMULATION_DROITS.md`) |
| **RDV Service Public** (ANCT) | **passerelle présente, désactivée : prête à l'activation après obtention des identifiants ANCT et test sur leur environnement de démonstration** (`RDV_SERVICE_PUBLIC.md`) |
| **rdv-insertion** (GIP Plateforme de l'inclusion) | passerelle présente, désactivée : un compte de test est nécessaire (`RDV_INSERTION.md`) |
| **data·inclusion** (offre d'insertion) | en service, par fichiers publics copiés dans CID (`DATA_INCLUSION.md`) |
| **ProConnect** (DINUM) | prêt, désactivé : inscription par une collectivité (`PROCONNECT.md`) |

## Licence

AGPL v3 (`../LICENCE.md`). Les parties reprises de Mon Suivi Social v2 (ANCT) le sont sous licence MIT.
