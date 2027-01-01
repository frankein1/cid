# Jeunes majeurs, assistants familiaux, adoption et pupilles

Menu **Accompagnement → Aide sociale à l'enfance**. Chaque agent ne voit que les onglets auxquels ses droits donnent accès. Les délais cités ici viennent de `normes.py` (voir `ENFANCE_REGLES.md`).

| Onglet | Capacité | Qui décide |
|---|---|---|
| Jeunes majeurs | `ase_referent` ou mission « jeunes majeurs » (ses demandes), `ase_piloter` (sa MDS), `ip_pief` (tout) | Cadre de la MDS ou inspecteur |
| Assistants familiaux | `af_gerer` | `af_gerer` |
| Adoption | `adoption_gerer` | `adoption_gerer` |
| Pupilles de l'État | `adoption_gerer`, `ip_pief` (sans décider) | `adoption_gerer` |

Deux profils sont fournis : « Service de l'accueil familial » et « Service adoption ». Une mise à jour les crée sans les donner à personne : l'administrateur les attribue. Les candidats à l'adoption sont invisibles des MDS.

## Jeunes majeurs

La demande note la situation et les six besoins de l'article R. 222-6. CID indique si la prise en charge est un droit ou une possibilité ; il ne décide pas. Un accord ouvre une mesure de douze mois au plus, arrêtée au plus tard la veille des 21 ans. Un refus est motivé.

Deux entretiens sont suivis : à dix-sept ans pour un enfant accueilli, et six mois après la sortie (liste en haut de l'onglet « Mesures »).

## Assistants familiaux

Demande, décision sous quatre mois (six si prolongée), cinq ans, sans limitation au renouvellement avec le diplôme, trois places au plus sauf dérogation motivée (les relais ne comptent pas), attestation d'honorabilité, renouvellement, suspension, retrait. Un lieu d'accueil d'une mesure peut être relié à un assistant familial agréé : CID compte les places occupées et prévient en cas de dépassement ou d'agrément interrompu.

Le contrôle tous les trois ans et l'agrément limité aux accueils relais viennent de la loi de 2026 et restent inactifs jusque-là.

## Adoption

Information sous deux mois, confirmation, décision sous neuf mois, avis favorable de la commission obligatoire, agrément de cinq ans, confirmation annuelle, entretien de la deuxième année. Une attestation d'honorabilité de moins de six mois est demandée à la confirmation, puis chaque année. L'arrivée d'un enfant met fin à l'agrément ; pour un pupille placé, il reste valable jusqu'au jugement.

## Pupilles

Les six cas d'admission et leurs délais, arrêté, recours, conseil de famille dans les deux mois de l'admission puis chaque année, projet de vie. Un placement en vue d'adoption n'est enregistré qu'avec l'accord du conseil de famille, et jamais pendant un recours. L'adoption demande le consentement de l'enfant de plus de treize ans, ou l'avis d'un administrateur ad hoc s'il ne peut pas consentir. La personne qui accueille déjà l'enfant peut l'adopter sans agrément.

## À retravailler avec un service

- Courriers et arrêtés (agrément, refus, admission), pièces de la GED, statistiques.
- Avis de la commission consultative paritaire avant un retrait : noté comme étape, pas exigé.
- Demande d'accès aux origines, adoption internationale, transfert de tutelle entre Départements : non traités.
- Délaissement parental et accueil de suppléance parentale : non traités, décrets attendus.
- Durées de conservation propres à ces dossiers : aucune suppression automatique.
