# Référent social

Une personne connue de la MDS a un « référent social » (champ `referent_mds` de la fiche).
Les règles se règlent dans l'administration : **Planning → Règles du référent social** (une seule fiche).

| Réglage | Valeurs | Par défaut |
|---|---|---|
| Rôle du référent | Prioritaire (ses créneaux d'abord) / Exclusif (lui seul reçoit ; sinon le cadre décide) | Prioritaire |
| Qui peut changer le référent | Le cadre seulement / Tout agent qui peut modifier la fiche | Tout agent |
| Astreintes d'urgence | oui / non | non |
| Critères d'urgence | texte affiché à l'accueil | vide |

## Mode exclusif

- Accueil (téléphone ou physique) : seuls les créneaux du référent sont proposés. S'il est absent, l'agent d'accueil
  transmet au cadre ; s'il y a une astreinte et que la personne répond aux critères d'urgence, il peut réserver sur l'astreinte.
- RDV social en ligne (RDV Service Public) : CID publie pour chaque motif une seconde version « (avec votre référent) »
  (motif de suivi). Le lien d'invitation d'un usager qui a un référent ne montre que les créneaux de ce référent :
  CID déclare le référent dans RDV-Solidarités et ajoute `referent_ids[]` au lien. Sans référent, ou si le référent est
  absent, lien ordinaire (créneaux de la MDS). Le référent doit avoir un compte RDV-Solidarités dans l'organisation
  de la MDS (même courriel que dans CID). Les permanences déjà publiées avant le passage en mode exclusif ne proposent
  le motif de suivi qu'à leur prochaine publication. Filet de sécurité : un RDV pris quand même avec un autre agent,
  ou pendant l'absence du référent, part dans la file du cadre.
- rdv-insertion : le RDV va dans l'agenda du référent ; s'il est absent, le créneau reste sans agent et part dans la file du cadre.
- Le cadre (page **Planning → Référents : décisions du cadre**) déclare les absences longues, fixe les astreintes,
  et pour chaque demande : désigne un agent, met en attente du retour du référent, ou clôt.

## Historique

Tout changement de référent (1er RDV reçu, modification de la fiche avec motif obligatoire, transfert, retrait) est
tracé dans « Historique des référents ».

Exemple d'organisation : mode exclusif, changement par le cadre, astreintes oui.
