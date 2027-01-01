# Mesures de protection de l'enfance

Registre des mesures d'un enfant suivi par l'aide sociale à l'enfance : aides à domicile, AEMO, accueils et placements, avec leurs échéances. Menu **Accompagnement → Aide sociale à l'enfance**, onglet « Mesures ».

## Ce que fait le module

- **Une mesure = un enfant et une décision.** Administratives : TISF, AED, accueil provisoire, accueil d'un jeune majeur. Judiciaires : AEMO (renforcée ou non), placement.
- **Depuis une IP** : quand l'inspecteur clôt l'IP par une AED ou une saisine du procureur, un bloc « Mesures de protection » propose d'ouvrir la mesure pour chaque enfant. L'enfant doit avoir un dossier dans CID. Pour une AED ou une TISF, la date de la décision est reprise ; pour une AEMO ou un placement, elle reste vide jusqu'à la décision du juge.
- **À compléter, puis en cours** : une mesure peut être enregistrée incomplète. « Mettre en cours » exige la décision et la date de début ; la fin prévue est calculée si elle est vide.
- **Renouvellement** : une nouvelle mesure reliée à la précédente. L'ancienne se termine quand la nouvelle est mise en cours ; le lieu d'accueil est repris.
- **Jeunes majeurs** : la mesure est ouverte aux moins de 21 ans et aux mineurs émancipés (art. L. 222-5 du CASF) ; CID signale une fin prévue après les 21 ans.
- **Lieux d'accueil successifs** : le lieu précédent s'arrête la veille de l'arrivée ; un accueil relais s'ajoute au lieu principal.
- **Suivi** : projet pour l'enfant, rapport de situation, évaluation de l'entourage, synthèse, audience, visite. Les trois premiers font avancer les échéances.
- **Échéances** : en orange quand elles approchent, en rouge une fois dépassées, sur la fiche et dans la liste (compteurs cliquables). CID prévient et ne bloque jamais une décision déjà prise. Aucun message automatique n'est envoyé pour une échéance.

## Qui voit quoi

| Capacité | Profils fournis | Droits |
|---|---|---|
| `ip_pief` | Inspecteur enfance famille | Toutes les mesures |
| `ase_piloter` | Cadres de MDS | Ouvrir, modifier, renouveler, terminer les mesures de leurs MDS |
| `ase_referent` | PMI | Être désigné référent de toute mesure |
| `ase_aed`, `ase_aemo`, `ase_tisf`, `ase_accueil`, `ase_jeune_majeur` | Missions, agent par agent (`MISSIONS.md`) | Pour cette nature de mesure, être désigné référent : voir la mesure, noter le suivi et les lieux d'accueil |

Les autres agents ne voient ni la mesure ni son existence sur la fiche de l'enfant. Consultations et modifications sont inscrites au journal d'activité. Un enfant ayant une mesure, même terminée, n'est jamais proposé à l'archivage.

Sur un serveur déjà installé, la migration donne `ase_piloter` aux profils qui pilotent les IP et `ase_referent` à ceux qui les évaluent ; une seconde remplace, pour les agents sociaux, `ase_referent` par les missions. Il n'y a pas de commande à lancer.

## Règles légales et choix locaux

Les règles de la loi ne se modifient pas dans CID : elles sont dans l'onglet « Règles légales », avec leur article. Voir `ENFANCE_REGLES.md`, y compris pour activer la loi votée le 17 décembre 2026.

Le Département règle seulement ce que la loi lui laisse, dans Administration → **Paramètres des mesures de protection** : durée proposée d'une AED et d'une TISF, délai d'alerte, et délais plus courts que la loi pour le projet pour l'enfant et le rapport de situation.

## Pas encore fait

- Pièces de la GED rattachées à une mesure, trames du projet pour l'enfant et du rapport de situation, statistiques.
- Dossier numérique partagé et référentiels nationaux des logiciels de protection de l'enfance : décrets et arrêtés attendus.

Jeunes majeurs, assistants familiaux, adoption et pupilles : voir `ENFANCE_DOSSIERS.md`.
