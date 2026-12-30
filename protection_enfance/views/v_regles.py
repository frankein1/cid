# =============================================================================
# CID - Application web de gestion des dossiers sociaux numériques
# Copyright (c) 2026 Frederic Cotta & Eric Janoyer
# assistance technique : IA
# SPDX-License-identifier : AGPL-3.0-or-later
# ce programme est un logiciel libre tel que défini dans la licence AGPL et distribué dans l'espoir
# qu'il sera utile, mais sans aucune garantie. Il vous appartient donc de souscrire, si vous le souhaitez,
# un contrat de maintenance (auprès du prestataire de votre choix) afin d'en garantir l'installation
# et la disponibilité.
# =============================================================================

# protection_enfance/views/v_regles.py
"""Règles légales appliquées par CID : table fonction / article, à l'écran et en CSV (recette, contrôle). Lecture seule."""
import csv

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import render

from core.templatetags.capacites import acces_ip, acces_mesures
from protection_enfance import normes
from protection_enfance.models import ParametresEnfance

LOCAUX = ('duree_aed_mois', 'duree_tisf_mois', 'delai_ppe_mois', 'rapport_mois', 'alerte_jours')


def _locaux():
    p = ParametresEnfance.courant()
    return [(ParametresEnfance._meta.get_field(c).verbose_name, getattr(p, c)) for c in LOCAUX]


@login_required
def regles(request):
    user = request.user
    if not (acces_mesures(user) or acces_ip(user) or user.a_la_capacite('peut_administrer')):
        return HttpResponseForbidden("Module réservé aux professionnels de la protection de l'enfance.")
    if request.GET.get('export') == 'csv':
        return _csv()
    domaines = {}
    for r in normes.REGLES:
        domaines.setdefault(r.domaine, []).append(r)
    from protection_enfance.views.v_dossiers import onglets
    versions = [(r, v) for r in normes.REGLES for v in r.versions]
    return render(request, 'protection_enfance/regles.html', {
        'onglets': onglets(user, 'regles'), 'domaines': domaines.items(), 'locaux': _locaux(), 'version': normes.VERSION_NOYAU,
        'date_loi': normes.DATE_LOI_2026, 'source_loi': normes.SOURCE_LOI_2026,
        'nb_a_valider': sum(not v.verifie for _, v in versions), 'nb_versions': len(versions)})


def _csv():
    reponse = HttpResponse("\ufeff", content_type='text/csv; charset=utf-8')
    reponse['Content-Disposition'] = f'attachment; filename="regles_protection_enfance_{normes.VERSION_NOYAU}.csv"'
    w = csv.writer(reponse, delimiter=';')
    w.writerow(['nature', 'code', 'domaine', 'intitule', 'regle', 'valeur', 'unite', 'article', 'texte', 'etat',
                'fonction_cid', 'dans_cid', 'source', 'version_noyau'])
    for r in normes.REGLES:
        for v in r.versions:
            w.writerow(['normatif', r.code, r.domaine, r.libelle, v.regle, '' if v.valeur is None else v.valeur, r.unite,
                        v.article, normes.NOM_LOI_2026 if v.texte == normes.LOI_2026 else 'Texte en vigueur', v.etat,
                        r.fonction, 'oui' if r.couverte else 'non', v.source, normes.VERSION_NOYAU])
    for libelle, valeur in _locaux():
        w.writerow(['paramétrable', '', 'Choix du Département', libelle, '', '' if valeur is None else valeur, '', '', '',
                    '', 'Administration', 'oui', '', ''])
    return reponse
