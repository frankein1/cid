# Missions des agents

L'organisation change d'une MDS et d'un Département à l'autre : dans une petite MDS, les agents sociaux évaluent les IP ; ailleurs, c'est une équipe à part. CID ne fige donc pas la répartition. Le **profil métier** donne les droits communs (aides, RSA, logement) et chaque **mission** se coche agent par agent. Renommer ou désactiver une mission (Administration → Profils) est conservé lors des mises à jour.

| Mission | Code | Permet |
|---|---|---|
| IP enfance | `MISSION_IP` | Faire partie d'un binôme d'évaluation |
| AED | `MISSION_AED` | Être référent d'une AED |
| AEMO | `MISSION_AEMO` | Être référent d'une AEMO |
| TISF | `MISSION_TISF` | Être référent d'une intervention TISF |
| Accueils | `MISSION_ACCUEIL` | Être référent d'un accueil provisoire ou d'un placement |
| Jeunes majeurs | `MISSION_JEUNES_MAJEURS` | Préparer et suivre une demande |
| Adultes vulnérables | `MISSION_AV` | Être référent d'une évaluation, rédiger le rapport |
| Adultes vulnérables, pilotage | `MISSION_AV_PILOTE` | Qualifier, constituer la cellule, viser |

- **Où les cocher** : MDS → gestion des agents → fiche de l'agent, « Missions confiées ». Le gestionnaire de la MDS peut le faire.
- **Cadres de MDS** : ils reçoivent d'office le pilotage des adultes vulnérables. Il se décoche.
- **PMI** : ses profils gardent les IP et toutes les mesures ; aucune mission à cocher.
- **Équipe IP** : cette case de la fiche ne donne pas de droit, elle propose l'agent en premier. Il lui faut aussi la mission IP.
- Une mission retirée n'enlève pas les dossiers déjà confiés : changez d'abord le référent ou le binôme.

## Serveur déjà installé

La migration `core 0014` fait le changement, sans commande à lancer. Les agents sociaux gardent les IP (à décocher si besoin) et les mesures ASE dont ils sont déjà référents ; ils perdent les autres mesures ASE et gagnent les adultes vulnérables. Les anciens profils « travailleur social évaluateur » et « cadre de MDS (qualification, visa) » deviennent des missions.

Code : `core/missions.py`. Tests : `core/tests_missions.py`.
