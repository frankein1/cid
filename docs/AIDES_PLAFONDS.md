# Plafonds et fréquence des aides financières

CID compare chaque demande d'**AFASE**, de **régie d'urgence**, de **secours aux adultes** ou de **chèques service (CAP)** aux règles du Département, avec le même moteur que le FSL (`core/plafonds.py`). Il **prévient, il ne bloque pas** : la décision reste au cadre.

## Saisir les règles

*Admin → Aides financières → Plafonds et fréquence des aides financières*. Une ligne par règle :

| Champ | Exemple |
|---|---|
| Aide | AFASE |
| Motif AFASE (facultatif) | Frais de cantine ; vide : toutes les AFASE |
| Maximum par demande | 300 € (AFASE : montant mensuel × durée) |
| Montant minimum | 20 € |
| Une aide au plus tous les … mois | 6 |
| Cumul maximum sur … mois glissants | 1 000 € sur 12 mois |

Les montants viennent du règlement ou des délibérations du Département : CID n'en propose aucun. **Sans règle saisie, rien ne change à l'écran.**

## Ce que voient les agents

- Un encart « **Repères du règlement** » sur la page de la demande, et sur la page de décision pour l'AFASE : montant, maximum, reste disponible, date de la dernière aide.
- Si l'accord du cadre sort des repères, un avertissement s'affiche après l'enregistrement. L'accord est bien enregistré.

## Ce qui est compté

- **AFASE** : les accords de toute la famille, comme l'historique des 12 mois déjà affiché. Une règle propre à un motif ne compte que les accords de ce motif.
- **Régie, secours, CAP** : les accords de l'usager.
- Une aide compte en entier à la date de la décision, même si elle est versée sur plusieurs mois.
- Les demandes refusées ou annulées ne comptent pas.

## Ce qui ne change pas

Les contrôles par **année civile** des secours aux adultes et des CAP, réglés dans *Paramètres des aides financières*, restent **bloquants**. Le maximum de la régie et les seuils de contrôle des AFASE restent aussi dans cette fiche.
