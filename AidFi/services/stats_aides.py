# =============================================================================
# CID - Application web pour les Maisons départementales de la solidarité
# Copyright (C) 2026 Frederic COTTA
# Assistance technique : IA
#
# SPDX-License-Identifier: AGPL-3.0-or-later
#
# Ce programme est un logiciel libre : vous pouvez le redistribuer et/ou le
# modifier selon les termes de la Licence Publique Générale Affero GNU publiée
# par la Free Software Foundation, soit la version 3 de la licence, soit (à
# votre gré) toute version ultérieure.
#
# Ce programme est distribué dans l'espoir qu'il sera utile, mais SANS AUCUNE
# GARANTIE. Voir le fichier LICENCE.md ou <https://gnu.org> pour
# plus de détails.
# =============================================================================

# =============================================================================
# © AGPL3 - CID - Developpeur : Frederic COTTA
# Assistance technique: l'IA
# Interdiction de réutilisation commerciale
# =============================================================================
# AidFi/services/stats_aides.py
"""
Statistiques des aides financières, MOIS PAR MOIS sur une année, avec cumuls.

Pour chaque aide (AFASE, chèques service, régie d'urgence) :
  - demandes déposées (mois de dépôt)        : nombre, montant demandé
  - accords / refus (mois de la décision)    : nombre, montant accordé
  - AFASE : transmissions au contrôle, demandes de paiement au logiciel comptable (mois de chaque étape)
  - délivrances (mois de délivrance)         : nombre, montant délivré
  - cumuls de l'année : demandé, accordé, délivré
  - AFASE : recours contre les refus (année du recours), issues, taux et délais
Les brouillons ne comptent pas. Montants en euros.
"""
from collections import defaultdict
from datetime import date
from decimal import Decimal

from django.utils import timezone

MOIS = ["Janvier", "Février", "Mars", "Avril", "Mai", "Juin", "Juillet", "Août",
        "Septembre", "Octobre", "Novembre", "Décembre"]
AIDES = [('AFASE', "AFASE"), ('CAP', "Chèques service (CAP)"), ('REGIE', "Régie d'urgence")]


def _jour(valeur):
    """Date (ou date-heure, ramenée à l'heure de Paris) → date."""
    if valeur is None:
        return None
    if hasattr(valeur, 'hour'):
        return timezone.localtime(valeur).date() if timezone.is_aware(valeur) else valeur.date()
    return valeur


def _vide():
    return {'deposees': 0, 'demande': Decimal(0), 'accords': 0, 'accorde': Decimal(0), 'refus': 0,
            'transmissions': 0, 'envois_regie': 0, 'delivrees': 0, 'delivre': Decimal(0)}


def dossiers(mds, annee, agent=None):
    """Une ligne par dossier touchant l'année (dépôt, décision ou délivrance dans l'année)."""
    from AidFi.models.m_generique import DemandeAide
    qs = (DemandeAide.objects.filter(beneficiaire__mds=mds).exclude(statut='BROUILLON')
          .select_related('type_aide', 'beneficiaire', 'cree_par'))
    if agent is not None:
        qs = qs.filter(cree_par=agent)
    lignes = []
    for d in qs:
        code = d.type_aide.code if d.type_aide_id else 'AUTRE'
        l = {'demande': d, 'code': code, 'depot': _jour(d.date_creation),
             'montant_demande': d.montant_sollicite or Decimal(0),
             'decision': None, 'accord': None, 'montant_accorde': None,
             'transmission': None, 'envoi_regie': None, 'delivrance': None, 'montant_delivre': None}
        if code == 'AFASE':
            dec = getattr(getattr(d, 'demandeafase', None), 'decision', None)
            if dec:
                l.update(decision=_jour(dec.date_decision), accord=dec.type_decision == 'ACCORD',
                         montant_accorde=dec.montant_accorde if dec.type_decision == 'ACCORD' else None,
                         envoi_regie=dec.date_demande_paiement or dec.date_envoi_regie,
                         transmission=_jour(dec.date_transmission_controle), delivrance=dec.date_delivrance,
                         montant_delivre=dec.montant_delivre)
                if dec.type_decision == 'AJO':
                    l['accord'] = None
        elif code == 'CAP':
            cap = getattr(d, 'demandecap', None)
            if cap and cap.date_decision:
                accord = cap.statut != 'REFUSEE'
                l.update(decision=_jour(cap.date_decision), accord=accord,
                         montant_accorde=Decimal(cap.montant_accorde or 0) if accord else None)
            if cap and cap.date_remise:
                l.update(delivrance=_jour(cap.date_remise), montant_delivre=Decimal(cap.montant_accorde or 0))
        elif code == 'REGIE' and hasattr(d, 'demanderegie'):
            r = d.demanderegie
            if r.date_decision:
                l.update(decision=_jour(r.date_decision), accord=r.statut != 'REFUSEE',
                         montant_accorde=r.montant_accorde if r.statut != 'REFUSEE' else None,
                         envoi_regie=_jour(r.date_decision) if r.statut != 'REFUSEE' else None)
            if r.date_versement:
                l.update(delivrance=_jour(r.date_versement), montant_delivre=r.montant_verse)
        if l['delivrance'] and l['depot']:
            l['delai_jours'] = (l['delivrance'] - l['depot']).days
        if any(x and x.year == annee for x in (l['depot'], l['decision'], l['transmission'], l['envoi_regie'], l['delivrance'])):
            lignes.append(l)
    return sorted(lignes, key=lambda l: l['depot'] or date.min)


def calculer(mds, annee, agent=None):
    lignes = dossiers(mds, annee, agent)
    par_aide = {code: [_vide() for _ in range(12)] for code, _ in AIDES}
    for l in lignes:
        mois = par_aide.setdefault(l['code'], [_vide() for _ in range(12)])
        if l['depot'] and l['depot'].year == annee:
            m = mois[l['depot'].month - 1]
            m['deposees'] += 1
            m['demande'] += l['montant_demande']
        if l['decision'] and l['decision'].year == annee:
            m = mois[l['decision'].month - 1]
            if l['accord']:
                m['accords'] += 1
                m['accorde'] += l['montant_accorde'] or 0
            elif l['accord'] is False:
                m['refus'] += 1
        if l['transmission'] and l['transmission'].year == annee:
            mois[l['transmission'].month - 1]['transmissions'] += 1
        if l['envoi_regie'] and l['envoi_regie'].year == annee:
            mois[l['envoi_regie'].month - 1]['envois_regie'] += 1
        if l['delivrance'] and l['delivrance'].year == annee:
            m = mois[l['delivrance'].month - 1]
            m['delivrees'] += 1
            m['delivre'] += l['montant_delivre'] or 0

    libelles = dict(AIDES)
    aides = []
    for code, mois in par_aide.items():
        cumul = _vide()
        lignes_mois = []
        for i, m in enumerate(mois):
            for k in cumul:
                cumul[k] += m[k]
            lignes_mois.append({'mois': MOIS[i], **m, 'cumul_demande': cumul['demande'],
                                'cumul_accorde': cumul['accorde'], 'cumul_delivre': cumul['delivre']})
        aides.append({'code': code, 'libelle': libelles.get(code, code), 'mois': lignes_mois,
                      'total': dict(cumul), 'a_des_donnees': any(v for v in cumul.values())})
    return {'aides': aides, 'dossiers': lignes, 'annee': annee, 'recours': recours(mds, annee, agent)}


def recours(mds, annee, agent=None):
    """Recours contre les refus d'AFASE de la MDS : recours de l'année (date du recours), issues, délais."""
    from AidFi.models.m_recours import RecoursAFASE
    from AidFi.models.m_afase import DecisionAFASE
    qs = RecoursAFASE.objects.filter(demande__beneficiaire__mds=mds, date_recours__year=annee)\
        .select_related('demande__beneficiaire', 'nouvelle_demande__decision')
    refus = DecisionAFASE.objects.filter(demande__beneficiaire__mds=mds, type_decision='REFUS',
                                         date_decision__year=annee)
    if agent is not None:
        qs = qs.filter(demande__cree_par=agent)
        refus = refus.filter(demande__cree_par=agent)
    liste = list(qs)
    par_issue = {code: sum(1 for r in liste if r.issue == code) for code, _ in RecoursAFASE.ISSUES}
    clos = [r for r in liste if r.issue != 'EN_COURS']
    delais = [r.delai_jours for r in clos if r.delai_jours is not None]
    nb_refus = refus.count()
    return {
        'liste': liste, 'nombre': len(liste), 'refus': nb_refus,
        'gracieux': sum(1 for r in liste if r.type_recours == 'GRACIEUX'),
        'contentieux': sum(1 for r in liste if r.type_recours == 'CONTENTIEUX'),
        'par_issue': par_issue, 'libelles_issue': dict(RecoursAFASE.ISSUES),
        'taux_recours': round(100 * len(liste) / nb_refus) if nb_refus else None,
        'taux_reformation': round(100 * par_issue['ACCORD'] / len(clos)) if clos else None,
        'delai_moyen': round(sum(delais) / len(delais)) if delais else None,
    }


def euros(v):
    return f"{v:.2f}".replace('.', ',') if v is not None else ""


def lignes_csv(resultat):
    yield ["Aide", "Mois", "Demandes déposées", "Montant demandé", "Accords", "Montant accordé", "Refus",
           "Transmis au contrôle", "Demandes de paiement (comptabilité)", "Délivrances", "Montant délivré", "Cumul demandé", "Cumul accordé", "Cumul délivré"]
    for a in resultat['aides']:
        if not a['a_des_donnees']:
            continue
        for m in a['mois']:
            yield [a['libelle'], m['mois'], m['deposees'], euros(m['demande']), m['accords'], euros(m['accorde']),
                   m['refus'], m['transmissions'], m['envois_regie'], m['delivrees'], euros(m['delivre']),
                   euros(m['cumul_demande']), euros(m['cumul_accorde']), euros(m['cumul_delivre'])]
    rc = resultat.get('recours')
    if rc:
        yield []
        yield ["Recours contre les refus d'AFASE", f"{rc['nombre']} recours", f"{rc['refus']} refus dans l'année",
               f"taux de recours {rc['taux_recours']} %" if rc['taux_recours'] is not None else "",
               f"refus réformés {rc['taux_reformation']} %" if rc['taux_reformation'] is not None else "",
               f"délai moyen {rc['delai_moyen']} jours" if rc['delai_moyen'] is not None else ""]
        yield ["AFASE refusée", "Usager", "Type", "Date du recours", "Issue", "Date de l'issue", "Délai (jours)",
               "Nouvelle AFASE", "Montant accordé"]
        fr2 = lambda d: d.strftime('%d/%m/%Y') if d else ""
        for r in rc['liste']:
            dec = getattr(r.nouvelle_demande, 'decision', None) if r.nouvelle_demande_id else None
            yield [r.demande_id, r.demande.beneficiaire.code_interne, r.get_type_recours_display(), fr2(r.date_recours),
                   r.get_issue_display(), fr2(r.date_issue), r.delai_jours if r.delai_jours is not None else "",
                   r.nouvelle_demande_id or "",
                   euros(dec.montant_accorde) if dec and dec.type_decision == 'ACCORD' else ""]
    yield []
    yield ["Dossier", "Usager", "Aide", "Déposé le", "Montant demandé", "Décision le", "Décision",
           "Montant accordé", "Transmis au contrôle le", "Paiement demandé le", "Délivré le", "Montant délivré", "Délai (jours)", "Agent"]
    fr = lambda d: d.strftime('%d/%m/%Y') if d else ""
    for l in resultat['dossiers']:
        d = l['demande']
        yield [d.pk, d.beneficiaire.code_interne, l['code'], fr(l['depot']), euros(l['montant_demande']),
               fr(l['decision']), {True: "Accord", False: "Refus", None: ""}[l['accord']],
               euros(l['montant_accorde']), fr(l['transmission']), fr(l['envoi_regie']), fr(l['delivrance']), euros(l['montant_delivre']),
               l.get('delai_jours', ""), (d.cree_par.get_full_name() or d.cree_par.username) if d.cree_par else ""]
