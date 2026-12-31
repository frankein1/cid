# Règles légales de la protection de l'enfance

Onglet **Aide sociale à l'enfance → Règles légales** : chaque règle, son article, la fonction de CID qui l'applique, sa valeur et son état. Export CSV pour un contrôle.

## Deux sortes de réglages

- **Normatif** : fixé par la loi, verrouillé. Les règles sont dans `protection_enfance/normes.py` et changent avec une version de CID, relue et testée. Aucun écran ni import ne les modifie.
- **Paramétrable** : choix du Département, dans l'administration. Un choix local peut préciser ou raccourcir un délai, jamais dépasser la loi. Chaque changement est inscrit au journal d'activité avec l'ancienne valeur.

## Ce que veulent dire les états

- **Vérifiée** : l'article a été relu sur un texte officiel. Le 30 décembre 2026, les articles cités du Code de l'action sociale et des familles et du Code civil ont été relus dans les [données ouvertes de Légifrance](https://echanges.dila.gouv.fr/OPENDATA/LEGI/), à jour au 29 décembre. Chaque règle renvoie à la version lue.
- **Article à valider** : la règle vient d'une source publique sérieuse (guide ministériel, service-public.fr, décision de justice), mais l'article n'a pas été relu sur Légifrance. Aucune règle n'est dans ce cas aujourd'hui.
- **Votée, pas encore applicable** : règle de la loi votée le 17 décembre 2026, non promulguée à la date de ce document.

Cette relecture vérifie les délais, les seuils et les numéros d'articles. Elle ne remplace pas l'avis d'un juriste sur la façon dont le service les applique.

## Appliquer la loi de décembre 2026

Source actuelle : [texte de la commission mixte paritaire](https://www.senat.fr/leg/pjl26-234.html).

1. Lire le texte publié au Journal officiel et ses dates d'entrée en vigueur : elles peuvent varier d'un article à l'autre.
2. Dans `normes.py`, corriger les règles `_loi(...)` si besoin, puis remplacer `DATE_LOI_2026 = None` par la date.
3. Changer `VERSION_NOYAU`, lancer les tests, publier la nouvelle version.

Si des articles entrent en vigueur à des dates différentes, `Version.date_effet` doit recevoir une date par règle : c'est à reprendre avec le texte publié. Les décrets attendus complètent les règles de la même façon.

## Changer une autre règle

Ajouter une `Version` à la règle, sans effacer l'ancienne : une mesure décidée avant continue de suivre la règle de son époque. Les décisions inscrivent la version des règles appliquée.
