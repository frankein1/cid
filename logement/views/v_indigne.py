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
# logement/views/v_indigne.py
"""Lutte contre le logement indigne : signalement, rapport de VAD (signé TS), fiche PDLHI (signée cadre), suivi."""
from datetime import datetime

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from mds.models import UserMDSProfile

from ..models import SignalementHabitatIndigne
from ..services import indigne, indigne_rapport, indigne_stats
from .v_copp import _date, _usager


def _membre(user, mds):
    return user.is_superuser or UserMDSProfile.objects.filter(user=user, mds=mds, actif=True).exists()


def _acces(request, pk):
    s = get_object_or_404(SignalementHabitatIndigne.objects.select_related('beneficiaire', 'mds', 'mds__responsable'),
                          pk=pk)
    voir = _membre(request.user, s.mds)
    ecrire = voir and request.user.a_la_capacite('peut_creer')
    return s, voir, ecrire


def _cadre(user, s):
    return user.is_superuser or (s.mds.responsable_id is not None and s.mds.responsable_id == user.pk)


def _champ(s, key, label, kind, choix):
    valeur = s.donnees.get(key, '')
    return {'key': key, 'label': label, 'kind': kind, 'choix': choix or [], 'valeur': valeur,
            'affiche': dict(choix or []).get(valeur, valeur) if choix else valeur}


def _rdvs_usager(s):
    """Rendez-vous du planning de l'usager, parmi lesquels rattacher la visite."""
    if not s.beneficiaire_id:
        return []
    from planning.models import CreneauRdv
    return CreneauRdv.objects.filter(beneficiaire=s.beneficiaire).order_by('-date', '-heure_debut')


def _journaliser_vad(s, user):
    """Le rapport de VAD signé entre dans le journal du dossier usager, relié au rendez-vous du planning."""
    if not s.beneficiaire_id:
        return
    from beneficiaire.models_journal import EntretienSocial
    date_vad = s.creneau.date if s.creneau_id else timezone.localdate()
    if s.entretien_id is None:
        s.entretien = EntretienSocial.objects.create(
            beneficiaire=s.beneficiaire, date=date_vad, mode=EntretienSocial.VAD, auteur=user,
            objet="Visite à domicile – logement indigne", synthese=s.rapport_vad, creneau=s.creneau,
            cree_par=user, modifie_par=user)
    else:
        e = s.entretien
        e.date, e.synthese, e.creneau, e.modifie_par = date_vad, s.rapport_vad, s.creneau, user
        e.save()


def _retirer_journal(s):
    if s.entretien_id:
        s.entretien.delete()
        s.entretien = None


def _champs_formulaire(s):
    """Sections avec, pour chaque rubrique, sa valeur courante (pour le gabarit)."""
    out = []
    for cle, titre, champs in indigne.SECTIONS:
        out.append({'titre': titre, 'champs': [
            _champ(s, key, label, kind, choix) for key, label, kind, choix in champs]})
    return out


@login_required
def indigne_liste(request):
    u = request.user
    qs = SignalementHabitatIndigne.objects.select_related('beneficiaire', 'mds')
    if not u.is_superuser:
        qs = qs.filter(mds__in=UserMDSProfile.objects.filter(user=u, actif=True).values('mds'))
    statut = request.GET.get('statut')
    if statut in dict(SignalementHabitatIndigne.STATUTS):
        qs = qs.filter(statut=statut)
    return render(request, 'logement/indigne_liste.html', {
        'signalements': qs, 'statuts': SignalementHabitatIndigne.STATUTS, 'statut': statut,
        'origines': SignalementHabitatIndigne.ORIGINES})


@login_required
@require_POST
def indigne_nouveau(request):
    p = request.POST
    origine = p.get('origine') if p.get('origine') in dict(SignalementHabitatIndigne.ORIGINES) else 'VAD'
    code = (p.get('code_interne') or '').strip()
    if code:
        from beneficiaire.models import Beneficiaire
        b = get_object_or_404(Beneficiaire.tous.select_related('mds'), code_interne=code)
        _, refus = _usager(request, code)
        if refus:
            return refus
        mds = b.mds
    else:
        b = None
        prof = UserMDSProfile.objects.filter(user=request.user, actif=True).order_by('-principale').first()
        if not prof and not request.user.is_superuser:
            return HttpResponseForbidden("Aucune MDS rattachée à votre compte.")
        mds = prof.mds if prof else None
        if mds is None:
            return HttpResponseForbidden("Précisez l'usager ou la MDS.")
    s = SignalementHabitatIndigne.objects.create(beneficiaire=b, mds=mds, origine=origine, cree_par=request.user)
    s.tracer(request.user, "Signalement créé", s.get_origine_display())
    s.save()
    messages.success(request, "Signalement créé. Renseignez la fiche, puis le rapport de VAD.")
    return redirect('logement:indigne_modifier', pk=s.pk)


@login_required
def indigne_detail(request, pk):
    s, voir, ecrire = _acces(request, pk)
    if not voir:
        return HttpResponseForbidden("Réservé aux agents de la MDS du signalement.")
    return render(request, 'logement/indigne_detail.html', {
        's': s, 'sections': _champs_formulaire(s), 'ecrire': ecrire,
        'peut_signer_fiche': ecrire and _cadre(request.user, s),
        'peut_suivre': ecrire and s.statut == s.ENVOYE})


@login_required
def indigne_modifier(request, pk):
    s, voir, ecrire = _acces(request, pk)
    if not ecrire:
        return HttpResponseForbidden("Réservé aux agents de la MDS du signalement.")
    if not s.modifiable:
        messages.error(request, "Ce signalement a été envoyé : il n'est plus modifiable.")
        return redirect('logement:indigne_detail', pk=s.pk)
    if request.method == 'POST':
        p = request.POST
        champs = indigne.champs_valides()
        nouvelles = {key: indigne.valeur_propre(key, p.get(key), champs) for key in champs}
        modifie_fiche = nouvelles != {k: s.donnees.get(k, '') for k in champs}
        s.donnees = nouvelles
        s.origine = p.get('origine') if p.get('origine') in dict(SignalementHabitatIndigne.ORIGINES) else s.origine
        s.permis_ville, s.permis_logement = bool(p.get('permis_ville')), bool(p.get('permis_logement'))
        s.date_saisine = _date(p.get('date_saisine'))
        rapport = (p.get('rapport_vad') or '').replace('\r\n', '\n').strip()
        modifie_vad = rapport != s.rapport_vad
        s.rapport_vad = rapport
        creneau_id = p.get('creneau') or None
        if creneau_id and (not s.beneficiaire_id or not _rdvs_usager(s).filter(pk=creneau_id).exists()):
            creneau_id = None
        s.creneau_id = creneau_id
        if modifie_vad and s.vad_signee:
            s.vad_signee_par, s.vad_date_signature = None, None
            _retirer_journal(s)
            s.tracer(request.user, "Signature du rapport de VAD retirée", "rapport modifié")
        if modifie_fiche and s.fiche_signee:
            s.fiche_signee_par, s.fiche_date_signature = None, None
            s.tracer(request.user, "Signature de la fiche retirée", "fiche modifiée")
        s.tracer(request.user, "Signalement modifié")
        s.save()
        if s.vad_signee and s.entretien_id:
            _journaliser_vad(s, request.user)   # rendez-vous modifié après signature : journal à jour
            s.save()
        messages.success(request, "Signalement enregistré.")
        return redirect('logement:indigne_detail', pk=s.pk)
    return render(request, 'logement/indigne_form.html', {
        's': s, 'sections': _champs_formulaire(s), 'origines': SignalementHabitatIndigne.ORIGINES,
        'rdvs': _rdvs_usager(s)[:40],
        'rapport_affiche': s.rapport_vad or indigne_rapport.introduction(s)})


@login_required
@require_POST
def indigne_action(request, pk):
    s, voir, ecrire = _acces(request, pk)
    if not voir:
        return HttpResponseForbidden("Réservé aux agents de la MDS du signalement.")
    if not ecrire and not _cadre(request.user, s):
        return HttpResponseForbidden("Action réservée aux agents de la MDS.")
    action = request.POST.get('action')
    maintenant = timezone.now()
    if action == 'signer_vad' and ecrire and s.statut != s.CLOS:
        if not s.rapport_vad:
            messages.error(request, "Rédigez le rapport de VAD avant de le signer.")
        elif not s.date_saisine:
            messages.error(request, "Renseignez la date de saisine de la MDS avant de signer la note.")
        else:
            s.vad_signee_par, s.vad_date_signature = request.user, maintenant
            if s.creneau_id and s.creneau.statut == 'RESERVE':
                s.creneau.statut = 'VENU_RECU'
                s.creneau.save(update_fields=['statut'])
            _journaliser_vad(s, request.user)
            s.tracer(request.user, "Rapport de VAD signé",
                     "versé au journal de l'usager" if s.beneficiaire_id else "")
            messages.success(request, "Rapport de VAD signé.")
    elif action == 'signer_fiche' and s.modifiable and _cadre(request.user, s):
        s.fiche_signee_par, s.fiche_date_signature = request.user, maintenant
        s.tracer(request.user, "Fiche PDLHI signée (cadre)")
        messages.success(request, "Fiche PDLHI signée.")
    elif action == 'envoyer' and ecrire and s.modifiable:
        if not s.fiche_signee:
            messages.error(request, "La fiche doit être signée par le cadre avant l'envoi.")
        else:
            s.statut = s.ENVOYE
            s.date_envoi = _date(request.POST.get('date_envoi')) or timezone.localdate()
            s.tracer(request.user, "Fiche envoyée au PDLHI", s.date_envoi.strftime('%d/%m/%Y'))
            messages.success(request, "Signalement marqué comme envoyé au PDLHI.")
    elif action == 'suivi' and ecrire and s.statut == s.ENVOYE:
        p = request.POST
        s.reponse_pdlhi = (p.get('reponse_pdlhi') or '').strip()
        s.suite = (p.get('suite') or '').strip()
        s.enquete_salubrite = bool(p.get('enquete_salubrite'))
        s.bascule_dalo = bool(p.get('bascule_dalo'))
        s.tracer(request.user, "Suivi mis à jour")
        messages.success(request, "Suivi enregistré.")
    elif action == 'creer_rdv_vad' and ecrire and s.statut != s.CLOS:
        msg = _creer_rdv_vad(request, s)
        if msg:
            messages.error(request, msg)
        else:
            messages.success(request, "Rendez-vous de visite créé dans le planning.")
    elif action == 'clore' and ecrire and s.statut == s.ENVOYE:
        s.statut = s.CLOS
        s.tracer(request.user, "Signalement clos")
    else:
        messages.error(request, "Action impossible dans l'état actuel du signalement.")
        return redirect('logement:indigne_detail', pk=s.pk)
    s.save()
    return redirect('logement:indigne_detail', pk=s.pk)


def _heure(v):
    try:
        return datetime.strptime(v or '', '%H:%M').time()
    except ValueError:
        return None


def _creer_rdv_vad(request, s):
    """Rendez-vous VAD depuis le signalement, avec les règles du planning (horaires, date, conflit de l'agent).
    Retourne un message d'erreur, ou None si le rendez-vous est créé."""
    from planning.agenda import conflits_agent
    from planning.models import CreneauRdv
    if s.creneau_id:
        return "Ce signalement a déjà un rendez-vous de visite."
    if not s.beneficiaire_id:
        return "Une visite à domicile concerne un usager : rattachez-le au signalement."
    if s.beneficiaire.mds_id != s.mds_id:
        return "Usager hors de la MDS du signalement."
    p = request.POST
    date, debut, fin = _date(p.get('date')), _heure(p.get('heure_debut')), _heure(p.get('heure_fin'))
    if not (date and debut and fin):
        return "Date et heures du rendez-vous à renseigner."
    if debut.minute % 10 or fin.minute % 10:
        return "Les horaires se saisissent par pas de 10 minutes (00, 10, 20, 30, 40 ou 50)."
    from planning.forms import lieu_du_rendez_vous
    lieu, erreur_lieu = lieu_du_rendez_vous('VAD', s.beneficiaire, '')
    if erreur_lieu:
        return erreur_lieu
    if s.date_saisine and date < s.date_saisine:
        return "Le rendez-vous ne peut pas précéder la saisine de la MDS."
    rdv = CreneauRdv(date=date, heure_debut=debut, heure_fin=fin, beneficiaire=s.beneficiaire, mds=s.mds,
                     agent=request.user, nature='VAD', domaine='SOCIAL', modalite='VAD', lieu_precis=lieu, statut='RESERVE',
                     cree_par=request.user, reserve_par=request.user, date_reservation=timezone.now())
    try:
        rdv.full_clean(exclude=['salle', 'agent', 'beneficiaire', 'mds'])
    except ValidationError as e:
        return " ".join(m for msgs in e.message_dict.values() for m in msgs) if hasattr(e, 'message_dict') \
            else " ".join(e.messages)
    conflit = conflits_agent(request.user, date, debut, fin).first()
    if conflit:
        return (f"Vous êtes déjà pris(e) de {conflit.heure_debut:%H:%M} à {conflit.heure_fin:%H:%M} ce jour-là.")
    rdv.save()
    s.creneau = rdv
    s.tracer(request.user, "Rendez-vous de visite créé", f"{date:%d/%m/%Y} {debut:%H:%M}")
    return None


@login_required
def indigne_note_pdf(request, pk):
    s, voir, _ = _acces(request, pk)
    if not voir:
        return HttpResponseForbidden("Réservé aux agents de la MDS du signalement.")
    agent = s.vad_signee_par if s.vad_signee else request.user
    rep = HttpResponse(indigne_rapport.note_pdf(s, agent), content_type='application/pdf')
    rep['Content-Disposition'] = f'inline; filename="VAD_{s.pk}.pdf"'
    return rep


@login_required
def indigne_stats_vue(request):
    if not indigne_stats.peut_voir_stats(request.user):
        return HttpResponseForbidden("Réservé aux personnes habilitées à consulter les statistiques.")
    annee = request.GET.get('annee')
    annee = int(annee) if (annee or '').isdigit() else None
    s = indigne_stats.statistiques(request.user, annee)
    if request.GET.get('format') == 'csv':
        rep = HttpResponse(indigne_stats.export_csv(s, annee), content_type='text/csv; charset=utf-8')
        rep['Content-Disposition'] = f'attachment; filename="habitat_indigne_{annee or "toutes_annees"}.csv"'
        return rep
    return render(request, 'logement/indigne_stats.html', {
        's': s, 'annee': annee, 'annees': indigne_stats.annees(request.user)})
