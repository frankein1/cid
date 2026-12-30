# Mesures de protection de l'enfance

Registre des mesures d'un enfant suivi par l'aide sociale à l'enfance : aides à domicile, AEMO, accueils et placements, avec leurs échéances. Menu **Accompagnement → Mesures de protection**.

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
| `ase_referent` | Travailleurs sociaux, PMI | Être désigné référent : voir la mesure, noter le suivi et les lieux d'accueil |

Les autres agents ne voient ni la mesure ni son existence sur la fiche de l'enfant. Consultations et modifications sont inscrites au journal d'activité. Un enfant ayant une mesure, même terminée, n'est jamais proposé à l'archivage.

Sur un serveur déjà installé, la migration donne `ase_piloter` aux profils qui pilotent les IP et `ase_referent` à ceux qui les évaluent. Il n'y a pas de commande à lancer.

## Délais réglables

Administration → **Paramètres des mesures de protection** (aussi dans l'import général des paramètres).

| Règle | Avant la loi de 2026 | Avec la loi de 2026 |
|---|---|---|
| Mesure administrative | 12 mois au plus | inchangé |
| AEMO | 24 mois au plus | inchangé |
| Placement | 24 mois au plus | 12 mois si l'enfant a moins de 3 ans le jour de la décision, 24 mois sinon |
| Renouvellement d'un placement | – | motif demandé |
| Projet pour l'enfant | 3 mois | inchangé |
| Rapport de situation | 12 mois ; 6 mois avant 2 ans | 6 mois avant 3 ans |
| Placement en urgence | – | évaluation de l'entourage sous 3 mois |
| Accueil hors du département | – | l'autre Département prévenu 1 mois avant, sans délai en urgence |
| Accord d'un seul des deux parents | signalé comme non prévu | possible ; date d'information de l'autre parent demandée |

### La loi votée le 17 décembre 2026

Source : [texte de la commission mixte paritaire](https://www.senat.fr/leg/pjl26-234.html). Le Conseil constitutionnel a été saisi le 28 décembre 2026 et la loi n'est pas promulguée à la date de ce document.

**Les nouvelles règles sont donc prêtes mais inactives.** Une fois la loi publiée au Journal officiel, vérifier le texte définitif et ses dates d'entrée en vigueur, corriger les délais si besoin, puis saisir la date dans « applicable à partir du ». Seules les décisions prises à partir de cette date suivent les nouvelles règles ; le rapport de situation, lui, change de rythme dès cette date pour toutes les mesures en cours.

## Pas encore fait

- Agrément des assistants familiaux et accueils relais (contrôles périodiques) : prochaine étape.
- Délaissement parental, suppléance parentale, adoption, pupilles de l'État.
- Dossier numérique partagé et référentiels nationaux des logiciels de protection de l'enfance : décrets et arrêtés attendus.
- Pièces de la GED rattachées à une mesure, trames du projet pour l'enfant et du rapport de situation, statistiques.
