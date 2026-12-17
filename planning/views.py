# =============================================================================
# CID - Application web pour les Maisons Départementales de la Solidarité
# Copyright (c) 2026 Frederic Cotta & Eric Janoyer
# assistance technique : IA
# SPDX-License-identifier : AGPL-3.0-or-later
# ce programme est un logiciel libre tel que défini dans la licence AGPL et distribué dans l'espoir
# qu'il sera utile, mais sans aucune garantie. Il vous appartient donc de souscrire, si vous le souhaitez,
# un contrat de maintenance (auprès du prestataire de votre choix) afin d'en garantir l'installation
# et la disponibilité.
# =============================================================================

"""
planning/views.py
VERSION FINALE CORRIGÉE - 21/05/2026
"""

from datetime import date, timedelta, datetime, time
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime
from django.http import JsonResponse, HttpResponse, FileResponse
from django.db.models import Q, Prefetch
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.template.loader import render_to_string
from beneficiaire.models import Beneficiaire

try:
    from mds.models import UserMDSProfile
except ImportError:
    UserMDSProfile = None

from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer

from .models import CreneauRdv, HistoriqueCreneau, JourBloque, PermanenceExterne
from .forms import RdvForm, GenererCreneauxForm, JourBloqueForm, PermanenceExterneForm 
from .utils import generer_creneaux_permanences, est_jour_ferie

User = get_user_model()

HEURE_DEBUT_MATIN = time(9, 0)
HEURE_FIN_MATIN = time(12, 0)
HEURE_DEBUT_APRES_MIDI = time(13, 30)
HEURE_FIN_APRES_MIDI = time(16, 30)


# =============================================================================
# SECTION 1 : CALENDRIER PRINCIPAL
# =============================================================================

@login_required
def calendrier_rdv(request, beneficiaire_id=None):
    today = date.today()
    
    user = request.user
    
    if not (user.a_la_capacite('peut_creer') or user.a_la_capacite('peut_voir_stats')):
        messages.error(request, "Accès refusé au planning.")
        return redirect('core:dashboard')
    
    vue = request.GET.get('vue', 'mois')
    
    from mds.models import MDSReception
    try:
        profile = UserMDSProfile.objects.filter(user=request.user, actif=True).first()
        salles = MDSReception.objects.filter(mds=profile.mds, actif=True) if profile else MDSReception.objects.filter(actif=True)
    except:
        salles = MDSReception.objects.filter(actif=True)

    context = {
        'today': today,
        'salles': salles,
        'vue': vue,
        'horaires_reception': {
            'debut_matin': HEURE_DEBUT_MATIN.strftime('%H:%M'),
            'fin_matin': HEURE_FIN_MATIN.strftime('%H:%M'),
            'debut_apres_midi': HEURE_DEBUT_APRES_MIDI.strftime('%H:%M'),
            'fin_apres_midi': HEURE_FIN_APRES_MIDI.strftime('%H:%M')
        },
    }
    # Agenda unifié : légende des couleurs, filtre par agent, issues de rendez-vous
    from .views_agenda import contexte_calendrier
    context.update(contexte_calendrier(request))
    return render(request, 'planning/calendrier.html', context)


@login_required
def api_creneaux(request):
    start_raw = request.GET.get("start")
    end_raw = request.GET.get("end")
    
    start_date = parse_date(start_raw) or (parse_datetime(start_raw).date() if start_raw else None)
    end_date = parse_date(end_raw) or (parse_datetime(end_raw).date() if end_raw else None)

    events = []

    if start_date and end_date:
        curr = start_date
        while curr <= end_date:
            if est_jour_ferie(curr):
                events.append({
                    'title': 'FÉRIÉ',
                    'start': f"{curr.isoformat()}",
                    'allDay': True,
                    'display': 'background',
                    'backgroundColor': '#FEE2E2',
                })
            curr += timedelta(days=1)

    bloques = JourBloque.objects.filter(date__range=(start_date, end_date))
    for b in bloques:
        events.append({
            'id': f'bloque-{b.id}',
            'title': f"FERMÉ: {b.get_raison_display()}",
            'start': f"{b.date.isoformat()}T{b.heure_debut.isoformat()}",
            'end': f"{b.date.isoformat()}T{b.heure_fin.isoformat()}",
            'backgroundColor': '#991B1B',
            'borderColor': '#7F1D1D',
            'textColor': '#FFFFFF',
            'extendedProps': {'type': 'blocage'}
        })

    creneaux = CreneauRdv.objects.filter(date__range=(start_date, end_date))
    
    profile = UserMDSProfile.objects.filter(user=request.user, actif=True).first()
    if profile and profile.mds and not request.user.a_la_capacite('peut_administrer'):
        creneaux = creneaux.filter(salle__mds=profile.mds)

    for c in creneaux:
        if not c.peut_etre_vu_par(request.user):
            continue

        color_map = {
            'DISPONIBLE': '#10B981',
            'RESERVE': '#3B82F6',
            'VENU_RECU': '#6B7280',
            'ANNULE_MDS': '#FCA5A5',
        }
        color = color_map.get(c.statut, '#F59E0B')

        events.append({
            'id': c.id,
            'title': f"{c.agent.last_name if c.agent else 'MDS'} | {c.lieu_affichage}",
            'start': f"{c.date.isoformat()}T{c.heure_debut.isoformat()}",
            'end': f"{c.date.isoformat()}T{c.heure_fin.isoformat()}",
            'backgroundColor': color,
            'borderColor': color,
            'extendedProps': {
                'statut': c.statut,
                'agent': str(c.agent) if c.agent else "Non assigné",
                'salle': c.lieu_affichage,
                'peut_reserver': c.peut_etre_reserve_par(request.user),
            }
        })

    return JsonResponse(events, safe=False)


# =============================================================================
# SECTION 2 : RÉSERVATION, ANNULATION
# =============================================================================

@login_required
def reserver_rdv(request, creneau_id, beneficiaire_id=None):
    creneau = get_object_or_404(CreneauRdv, pk=creneau_id)
    
    if not beneficiaire_id:
        beneficiaire_id = request.GET.get('beneficiaire_id')
    
    beneficiaire = None
    if beneficiaire_id:
        beneficiaire = get_object_or_404(Beneficiaire, pk=beneficiaire_id)
        if not beneficiaire.peut_etre_vu_par(request.user):
            messages.error(request, "Accès non autorisé à ce bénéficiaire.")
            return redirect('planning:calendrier_rdv')
    
    if not creneau.is_disponible():
        messages.error(request, "Ce créneau n'est pas disponible.")
        return redirect('planning:calendrier_rdv')
    
    if request.method == 'POST':
        form = RdvForm(request.POST, instance=creneau, creneau=creneau, request=request)
    else:
        initial_data = {}
        if beneficiaire:
            initial_data['beneficiaire_recherche'] = f"{beneficiaire.nom} {beneficiaire.prenom} ({beneficiaire.code_interne})"
            initial_data['beneficiaire_id'] = beneficiaire.id
            from .agenda import est_premiere_fois
            initial_data['premiere_fois'] = est_premiere_fois(beneficiaire, creneau.mds or getattr(creneau.salle, 'mds', None))
        form = RdvForm(instance=creneau, creneau=creneau, request=request, initial=initial_data)
    
    if request.method == 'POST':
        if form.is_valid():
            rdv = form.save(commit=False)
            target_beneficiaire = rdv.beneficiaire or beneficiaire
            from .referent import apres_rdv_avec, verifier
            urgence = request.POST.get('urgence') == '1'
            permis, refus = verifier(target_beneficiaire, creneau.agent, creneau.date, creneau.heure_debut,
                                     request.user, urgence) if target_beneficiaire else (True, "")
            if not target_beneficiaire:
                messages.error(request, "Aucun bénéficiaire sélectionné.")
            elif not permis:
                messages.error(request, refus)
            else:
                reserve = rdv.reserver(request.user, target_beneficiaire, rdv.description)
                apres_rdv_avec(target_beneficiaire, creneau.agent)
                if urgence:
                    HistoriqueCreneau.objects.create(creneau=reserve, action='MODIFICATION', utilisateur=request.user,
                                                     commentaire="Urgence : placé sur une astreinte")
                # reserver() repart de la base : on y reporte les autres champs saisis
                reserve.domaine = form.cleaned_data['domaine']
                reserve.premiere_fois = form.cleaned_data['premiere_fois']
                reserve.accompagnant = form.cleaned_data.get('accompagnant')
                reserve.save(update_fields=['domaine', 'premiere_fois', 'accompagnant'])
                reserve.co_intervenants.set(form.cleaned_data.get('co_intervenants') or [])
                
                # Gestion du premier RDV (référent)
                est_premier_rdv = request.POST.get('est_premier_rdv', 'true') == 'true'
                if est_premier_rdv and rdv.statut == 'VENU_RECU':
                    from .referent import changer
                    changer(target_beneficiaire, rdv.agent, None, "1er rendez-vous reçu")
                
                messages.success(request, f"Rendez-vous confirmé pour le {creneau.date:%d/%m/%Y} à {creneau.heure_debut:%H:%M}")
                return redirect('beneficiaire:detail_beneficiaire', code_interne=target_beneficiaire.code_interne)
        else:
            messages.error(request, "Erreur dans le formulaire. Veuillez vérifier les champs.")
    
    est_premier_rdv = request.GET.get('est_premier_rdv', 'true') == 'true'
    
    return render(request, 'planning/reserver.html', {
        'form': form,
        'creneau': creneau,
        'beneficiaire': beneficiaire,
        'est_premier_rdv': est_premier_rdv,
        'urgence': request.GET.get('urgence') == '1' or request.POST.get('urgence') == '1',
    })


@login_required
def annuler_rdv(request, creneau_id):
    creneau = get_object_or_404(CreneauRdv, pk=creneau_id)
    if creneau.peut_etre_modifie_par(request.user):
        creneau.annuler(request.user)
        messages.success(request, "Le créneau a été libéré.")
    else:
        messages.error(request, "Droit d'annulation refusé.")
    return redirect('planning:calendrier_rdv')


# =============================================================================
# SECTION 3 : GÉNÉRATION DES CRÉNEAUX (CADRE)
# =============================================================================

@login_required
def generer_creneaux(request):
    if not request.user.a_la_capacite('planning_generer'):
        messages.error(request, "Seuls les gestionnaires peuvent générer des créneaux.")
        return redirect('planning:calendrier_rdv')

    if request.method == 'POST':
        form = GenererCreneauxForm(request.POST)
        if form.is_valid():
            try:
                profile = UserMDSProfile.objects.filter(user=request.user, actif=True).first()
                if not profile:
                    messages.error(request, "Vous n'êtes pas rattaché à une MDS active.")
                    return redirect('planning:calendrier_rdv')
                
                choix = form.cleaned_data['date_debut']
                date_debut = date.today()
                if choix == 'monday':
                    date_debut += timedelta(days=(7 - date.today().weekday()))
                elif choix == 'next_month':
                    date_debut = (date.today().replace(day=1) + timedelta(days=32)).replace(day=1)

                nb_semaines = form.cleaned_data['nombre_semaines']
                type_rdv = form.cleaned_data['type_rdv']
                date_fin = date_debut + timedelta(weeks=nb_semaines)
                
                creneaux = generer_creneaux_permanences(date_debut, nb_semaines, profile.mds, type_rdv)
                
                inclure_externes = form.cleaned_data.get('inclure_externes', True)
                if inclure_externes:
                    from .utils import generer_creneaux_depuis_permanences_externes
                    creneaux_externes = generer_creneaux_depuis_permanences_externes(
                        date_debut, date_fin, profile.mds
                    )
                    creneaux += creneaux_externes

                messages.success(request, f"Succès : {len(creneaux)} créneaux créés.")
                return redirect('planning:calendrier_rdv')
            except Exception as e:
                messages.error(request, f"Erreur de génération : {str(e)}")
                return redirect('planning:calendrier_rdv')
    else:
        form = GenererCreneauxForm()
    return render(request, 'planning/generer.html', {'form': form})


# =============================================================================
# SECTION 4 : JOURS BLOQUÉS
# =============================================================================

@login_required
def ajouter_jour_bloque(request):
    if not request.user.a_la_capacite('planning_bloquer'):
        messages.error(request, "Permission insuffisante.")
        return redirect('planning:calendrier_rdv')

    if request.method == 'POST':
        form = JourBloqueForm(request.POST, request=request)
        if form.is_valid():
            jb = form.save(commit=False)
            jb.cree_par = request.user
            jb.save()
            messages.success(request, "La période a été bloquée.")
            return redirect('planning:calendrier_rdv')
    else:
        form = JourBloqueForm(request=request)
    return render(request, 'planning/ajouter_jour_bloque.html', {'form': form})


# =============================================================================
# SECTION 5 : PLANNING ACCUEIL
# =============================================================================

@login_required
def planning_accueil_jour(request, date_str=None):
    if not request.user.a_la_capacite('peut_creer'):
        messages.error(request, "Accès refusé.")
        return redirect('core:dashboard')
    
    if date_str:
        try:
            date_affichage = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            date_affichage = date.today()
    else:
        date_affichage = date.today()
    
    date_precedente = date_affichage - timedelta(days=1)
    date_suivante = date_affichage + timedelta(days=1)
    
    profile = UserMDSProfile.objects.filter(user=request.user, actif=True).first()
    mds_courante = profile.mds if profile else None
    
    creneaux_query = CreneauRdv.objects.filter(date=date_affichage).select_related('agent', 'salle', 'beneficiaire').order_by('heure_debut')
    
    if mds_courante and not request.user.a_la_capacite('peut_administrer'):
        creneaux_query = creneaux_query.filter(salle__mds=mds_courante)
    
    creneaux = [c for c in creneaux_query if c.peut_etre_vu_par(request.user)]
    creneaux_matin = [c for c in creneaux if c.heure_debut < time(12, 30)]
    creneaux_apres_midi = [c for c in creneaux if c.heure_debut >= time(12, 30)]
    
    context = {
        'date_affichage': date_affichage,
        'date_precedente': date_precedente,
        'date_suivante': date_suivante,
        'creneaux_matin': creneaux_matin,
        'creneaux_apres_midi': creneaux_apres_midi,
        'total_creneaux': len(creneaux),
        'creneaux_reserves': len([c for c in creneaux if c.statut == 'RESERVE']),
        'est_ferie': est_jour_ferie(date_affichage),
        'mds_courante': mds_courante,
    }
    return render(request, 'planning/accueil_jour.html', context)


@login_required
def planning_accueil_semaine(request, date_str=None):
    if date_str:
        try:
            date_ref = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            date_ref = date.today()
    else:
        date_ref = date.today()
    
    debut_semaine = date_ref - timedelta(days=date_ref.weekday())
    fin_semaine = debut_semaine + timedelta(days=6)
    
    profile = UserMDSProfile.objects.filter(user=request.user, actif=True).first()
    
    creneaux_query = CreneauRdv.objects.filter(date__range=[debut_semaine, fin_semaine]).select_related('agent', 'salle', 'beneficiaire').order_by('date', 'heure_debut')
    
    if profile and profile.mds and not request.user.a_la_capacite('peut_administrer'):
        creneaux_query = creneaux_query.filter(salle__mds=profile.mds)
    
    creneaux_par_jour = {}
    for i in range(7):
        jour = debut_semaine + timedelta(days=i)
        creneaux_par_jour[jour] = [c for c in creneaux_query if c.date == jour and c.peut_etre_vu_par(request.user)]
    
    context = {
        'debut_semaine': debut_semaine,
        'fin_semaine': fin_semaine,
        'creneaux_par_jour': creneaux_par_jour,
        'semaine_precedente': debut_semaine - timedelta(days=7),
        'semaine_suivante': debut_semaine + timedelta(days=7),
    }
    return render(request, 'planning/accueil_semaine.html', context)


# =============================================================================
# SECTION 6 : EXPORTS OUTLOOK ET PDF
# =============================================================================

@login_required
def export_planning_ical(request):
    try:
        from icalendar import Calendar, Event as iCalEvent
    except ImportError:
        messages.error(request, "Bibliothèque icalendar manquante.")
        return redirect('planning:calendrier_rdv')
    
    agent_id = request.GET.get('agent')
    creneaux = CreneauRdv.objects.filter(date__gte=date.today()).select_related('agent', 'salle')
    
    if agent_id:
        creneaux = creneaux.filter(agent_id=agent_id)

    cal = Calendar()
    cal.add('prodid', '-//MDS Planning//FR')
    cal.add('version', '2.0')
    
    for c in creneaux:
        if c.peut_etre_vu_par(request.user):
            event = iCalEvent()
            event.add('summary', f"RDV - {c.lieu_affichage}")
            event.add('dtstart', datetime.combine(c.date, c.heure_debut))
            event.add('dtend', datetime.combine(c.date, c.heure_fin))
            event.add('uid', f"creneau-{c.id}@mds.local")
            cal.add_component(event)
    
    response = HttpResponse(cal.to_ical(), content_type='text/calendar')
    response['Content-Disposition'] = 'attachment; filename="planning.ics"'
    return response


@login_required
def exporter_planning_agent_outlook(request, agent_id):
    return redirect(f"{reverse('planning:export_ical')}?agent={agent_id}")


@login_required
def exporter_mes_permanences_ics(request):
    try:
        from icalendar import Calendar, Event as iCalEvent
    except ImportError:
        messages.error(request, "Bibliothèque icalendar manquante.")
        return redirect('planning:calendrier_rdv')
    
    creneaux = CreneauRdv.objects.filter(
        agent=request.user,
        date__gte=date.today(),
        statut='DISPONIBLE'
    ).select_related('salle')
    
    cal = Calendar()
    cal.add('prodid', '-//MDS Planning//FR')
    cal.add('version', '2.0')
    
    for c in creneaux:
        event = iCalEvent()
        event.add('summary', f"Permanence MDS - {c.lieu_affichage}")
        event.add('dtstart', datetime.combine(c.date, c.heure_debut))
        event.add('dtend', datetime.combine(c.date, c.heure_fin))
        event.add('uid', f"permanence-{c.id}@mds.local")
        cal.add_component(event)
    
    response = HttpResponse(cal.to_ical(), content_type='text/calendar')
    response['Content-Disposition'] = 'attachment; filename="mes_permanences.ics"'
    return response


@login_required
def imprimer_planning_jour_pdf(request, date_str):
    try:
        date_affichage = datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        return redirect('planning:planning_accueil_jour')
    
    profile = UserMDSProfile.objects.filter(user=request.user, actif=True).first()
    
    creneaux = CreneauRdv.objects.filter(date=date_affichage).select_related('agent', 'salle', 'beneficiaire').order_by('heure_debut')
    if profile and profile.mds and not request.user.a_la_capacite('peut_administrer'):
        creneaux = creneaux.filter(salle__mds=profile.mds)

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A4))
    elements = []
    
    styles = getSampleStyleSheet()
    titre = f"Planning MDS - {date_affichage.strftime('%d/%m/%Y')}"
    elements.append(Paragraph(titre, styles['Title']))
    
    data = [['Heure', 'Salle', 'Bénéficiaire', 'Agent', 'Statut']]
    for c in creneaux:
        if c.peut_etre_vu_par(request.user):
            data.append([
                f"{c.heure_debut.strftime('%H:%M')}",
                c.lieu_affichage,
                str(c.beneficiaire) if c.beneficiaire else "-",
                c.agent.get_full_name() if c.agent else "-",
                c.get_statut_display()
            ])
    
    table = Table(data, colWidths=[3*cm, 4*cm, 8*cm, 5*cm, 4*cm])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.grey),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('GRID', (0,0), (-1,-1), 0.5, colors.black),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    elements.append(table)
    
    doc.build(elements)
    buffer.seek(0)
    return FileResponse(buffer, content_type='application/pdf', filename=f"planning_{date_str}.pdf")


# =============================================================================
# SECTION 7 : MES PERMANENCES (AGENT)
# =============================================================================

# =============================================================================
# SECTION 8 : RDV CONTEXTUALISÉ DEPUIS BÉNÉFICIAIRE
# =============================================================================

@login_required
def creer_rdv_depuis_beneficiaire(request, beneficiaire_id):
    from beneficiaire.models import Beneficiaire
    from datetime import date, timedelta
    from django.urls import reverse
    from django.shortcuts import redirect, get_object_or_404
    from django.contrib import messages
    
    beneficiaire = get_object_or_404(Beneficiaire, id=beneficiaire_id)
    
    if not beneficiaire.peut_etre_vu_par(request.user):
        messages.error(request, "Accès non autorisé à ce bénéficiaire.")
        return redirect('beneficiaire:detail_beneficiaire', code_interne=beneficiaire.code_interne)
    
    # On ne touche pas au référent ici, on laisse choisir_creneau faire le travail
    return redirect('planning:choisir_creneau', beneficiaire_id=beneficiaire.id)


# =============================================================================
# SECTION 9 : API AUTOCOMPLÉTION BÉNÉFICIAIRE
# =============================================================================

@login_required
def api_recherche_beneficiaire(request):
    from beneficiaire.models import Beneficiaire
    from django.db.models import Q
    
    q = request.GET.get('q', '')
    if len(q) < 3:
        return JsonResponse({'results': []})
    
    mds = request.user.mds_principale
    if not mds:
        return JsonResponse({'results': []})
    
    beneficiaires = Beneficiaire.objects.filter(
        Q(nom__icontains=q) | Q(prenom__icontains=q) | Q(code_interne__icontains=q),
        mds=mds,
        statut='ACTIF'
    )[:20]
    
    results = [
        {'id': b.id, 'text': f"{b.nom} {b.prenom} ({b.code_interne})"}
        for b in beneficiaires
    ]
    return JsonResponse({'results': results})


# =============================================================================
# SECTION 10 : CHOISIR UN CRÉNEAU (POUR BÉNÉFICIAIRE)
# =============================================================================

@login_required
def choisir_creneau(request, beneficiaire_id):
    """
    Vue intermédiaire : affiche la liste des créneaux disponibles
    pour un bénéficiaire.
    """
    from beneficiaire.models import Beneficiaire
    from datetime import date, timedelta
    from django.db.models import Q
    
    beneficiaire = get_object_or_404(Beneficiaire, id=beneficiaire_id)
    
    if not beneficiaire.peut_etre_vu_par(request.user):
        messages.error(request, "Accès non autorisé à ce bénéficiaire.")
        return redirect('beneficiaire:detail_beneficiaire', code_interne=beneficiaire.code_interne)
    
    # 1. Période de recherche
    start_date = date.today() + timedelta(days=2)
    end_date = start_date + timedelta(days=15)
    
    # 2. Créneaux libres de la MDS (le référent en premier)
    tous = list(CreneauRdv.objects.filter(
        date__gte=start_date, date__lte=end_date, agent__isnull=False, statut='DISPONIBLE',
        salle__mds=beneficiaire.mds).select_related('agent', 'salle').order_by('date', 'heure_debut'))
    referent_id = beneficiaire.referent_mds_id
    tous.sort(key=lambda c: (c.agent_id != referent_id, c.date, c.heure_debut))

    # 3. Règles du référent social (planning/referent.py) : en mode exclusif, seuls ses créneaux,
    #    les astreintes d'urgence (dès aujourd'hui) et la file du cadre s'il est absent
    from .referent import creneaux_proposes
    from .models_referent import ParametresReferent
    urgences = CreneauRdv.objects.filter(
        date__gte=date.today(), date__lt=start_date, agent__isnull=False, statut='DISPONIBLE',
        salle__mds=beneficiaire.mds).select_related('agent', 'salle').order_by('date', 'heure_debut')
    creneaux, astreintes, message_referent, file_cadre = creneaux_proposes(beneficiaire, tous, request.user)
    if astreintes or message_referent:
        _p, _a, _m, _f = creneaux_proposes(beneficiaire, list(urgences), request.user)
        astreintes = sorted(_a + astreintes, key=lambda c: (c.date, c.heure_debut))

    return render(request, 'planning/choisir_creneau.html', {
        'creneaux': creneaux,
        'astreintes': astreintes,
        'beneficiaire': beneficiaire,
        'message_referent': message_referent,
        'file_cadre': file_cadre,
        'regles_referent': ParametresReferent.get(),
    })


# =============================================================================
# SECTION 11 : PERMANENCES EXTERNES (CADRE)
# =============================================================================

@login_required
def gerer_permanences_externes(request):
    if not request.user.a_la_capacite('planning_generer'):
        messages.error(request, "Accès réservé aux cadres gestionnaires.")
        return redirect('planning:calendrier_rdv')
    
    mds = request.user.mds_principale
    if not mds:
        messages.error(request, "Vous n'êtes pas rattaché à une MDS.")
        return redirect('planning:calendrier_rdv')
    
    permanences = PermanenceExterne.objects.filter(
        salle__mds=mds
    ).select_related('agent', 'salle').order_by('jour_semaine', 'heure_debut')
    
    if request.method == 'POST':
        form = PermanenceExterneForm(request.POST, user=request.user)
        if form.is_valid():
            perm = form.save(commit=False)
            perm.cree_par = request.user
            perm.save()
            messages.success(request, f"Permanence externe ajoutée : {perm.salle.nom} - {perm.get_jour_semaine_display()}")
            return redirect('planning:gerer_permanences_externes')
    else:
        form = PermanenceExterneForm(user=request.user)
    
    jours = dict(PermanenceExterne._meta.get_field('jour_semaine').choices)
    
    return render(request, 'planning/gerer_permanences_externes.html', {
        'permanences': permanences,
        'form': form,
        'mds': mds,
        'jours': jours,
    })


@login_required
def supprimer_permanence_externe(request, pk):
    if not request.user.a_la_capacite('planning_generer'):
        messages.error(request, "Accès refusé.")
        return redirect('planning:calendrier_rdv')
    
    perm = get_object_or_404(PermanenceExterne, pk=pk)
    mds = request.user.mds_principale
    
    if perm.salle.mds != mds and not request.user.a_la_capacite('peut_administrer'):
        messages.error(request, "Cette permanence n'appartient pas à votre MDS.")
        return redirect('planning:gerer_permanences_externes')
    
    if request.method == 'POST':
        nom = perm.salle.nom
        perm.delete()
        messages.success(request, f"Permanence pour {nom} supprimée.")
        return redirect('planning:gerer_permanences_externes')
    
    return render(request, 'planning/supprimer_permanence_externe.html', {'perm': perm})


# =============================================================================
# SECTION 12 : PLACEHOLDER
# =============================================================================

def preparer_sync_outlook_graph(request):
    messages.info(request, "Fonctionnalité prévue pour la phase 2.")
    return redirect('planning:calendrier_rdv')


# =============================================================================
# SECTION 13 : API POUR RÉCUPÉRER LA FAMILLE D'UN BÉNÉFICIAIRE
# =============================================================================

@login_required
def api_famille_beneficiaire(request, beneficiaire_id):
    """
    API JSON pour récupérer les membres de la famille d'un bénéficiaire
    (via les liens familiaux).
    """
    from beneficiaire.models import Beneficiaire, LienFamilial
    from django.db.models import Q
    
    beneficiaire = get_object_or_404(Beneficiaire, pk=beneficiaire_id)
    
    # Vérification des droits
    if not beneficiaire.peut_etre_vu_par(request.user):
        return JsonResponse({'results': []})
    
    # Récupérer les liens familiaux
    liens = LienFamilial.objects.filter(
        Q(personne_a=beneficiaire) | Q(personne_b=beneficiaire)
    ).select_related('personne_a', 'personne_b')
    
    ids_famille = {beneficiaire.id}
    for lien in liens:
        ids_famille.add(lien.personne_a_id)
        ids_famille.add(lien.personne_b_id)
    
    membres = Beneficiaire.objects.filter(
        id__in=ids_famille,
        statut='ACTIF'
    ).order_by('nom', 'prenom')
    
    results = [
        {'id': m.id, 'text': f"{m.nom} {m.prenom} ({m.code_interne})"}
        for m in membres
    ]
    return JsonResponse({'results': results})
