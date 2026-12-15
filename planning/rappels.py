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

# planning/rappels.py
"""
Rappels de rendez-vous envoyés aux usagers par courriel, la veille ou quelques jours avant.

Trois garde-fous :
- l'usager doit avoir donné son accord (case « Accepte les rappels de rendez-vous par courriel » de sa fiche) ;
- tant que le serveur de courriel du Département n'est pas configuré (EMAIL_BACKEND laissé à « dummy »),
  rien n'est envoyé ni marqué comme envoyé : les rappels partiront normalement une fois le serveur branché ;
- le courriel ne dit RIEN du motif du rendez-vous (IP, enfance, RSA…) : seulement le jour, l'heure et le lieu.
  Une boîte mail peut être lue par quelqu'un d'autre que l'usager.

À lancer une fois par jour : python manage.py rappels_rdv
"""
import logging
from datetime import timedelta

from django.conf import settings
from django.core.mail import EmailMessage
from django.utils import timezone

from .models import CreneauRdv

logger = logging.getLogger(__name__)

# Nombre de jours entre le rappel et le rendez-vous (2 = rappel le lundi pour un rendez-vous le mercredi)
JOURS_AVANT = int(getattr(settings, "RAPPEL_RDV_JOURS_AVANT", 2))

JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
        "novembre", "décembre"]


def envoi_actif():
    """Vrai si un vrai moyen d'envoi est configuré (le réglage par défaut « dummy » jette tout)."""
    return not settings.EMAIL_BACKEND.endswith("dummy.EmailBackend")


def rdvs_a_rappeler(jour):
    """Rendez-vous réservés du jour donné, dont l'usager a accepté les rappels et n'en a pas encore reçu."""
    return (CreneauRdv.objects
            .filter(date=jour, statut="RESERVE", rappel_envoye_le__isnull=True,
                    beneficiaire__accepte_rappels_courriel=True)
            .exclude(beneficiaire__email="")
            .exclude(beneficiaire__statut__in=["DECEDE", "ARCHIVE"])
            .exclude(nature="REUNION")
            .select_related("beneficiaire", "mds", "salle__mds"))


def _date_en_clair(d):
    return f"{JOURS[d.weekday()]} {d.day} {MOIS[d.month - 1]} {d.year}"


def texte_rappel(rdv):
    """(objet, corps) du courriel. Volontairement sans motif ni nom de l'agent."""
    mds = rdv.mds or (rdv.salle.mds if rdv.salle_id else None)
    nom_mds = mds.nom if mds else "votre Maison départementale de la solidarité"
    if rdv.nature == "TELEPHONIQUE":
        ou = "Il s'agit d'un rendez-vous téléphonique : vous serez appelé(e) à cette heure-là."
    elif rdv.modalite == "VAD":
        ou = "Le rendez-vous aura lieu à votre domicile."
    elif mds:
        ou = f"Adresse : {mds.adresse}, {mds.code_postal} {mds.ville}."
    else:
        ou = ""
    contact = f" au {mds.telephone}" if mds and mds.telephone else ""
    objet = f"Rappel : rendez-vous le {_date_en_clair(rdv.date)} à {rdv.heure_debut:%H:%M}"
    corps = (f"Bonjour,\n\n"
             f"Nous vous rappelons votre rendez-vous avec {nom_mds} le {_date_en_clair(rdv.date)} "
             f"à {rdv.heure_debut:%H:%M}.\n{ou}\n\n"
             f"En cas d'empêchement, merci de prévenir la MDS{contact}.\n\n"
             f"Ce message est envoyé automatiquement : merci de ne pas y répondre.\n\n{nom_mds}")
    return objet, corps


def envoyer_rappels(jour=None):
    """Envoie les rappels des rendez-vous du jour donné (par défaut : dans JOURS_AVANT jours). Renvoie le nombre envoyé."""
    if not envoi_actif():
        return 0
    jour = jour or timezone.localdate() + timedelta(days=JOURS_AVANT)
    n = 0
    for rdv in rdvs_a_rappeler(jour):
        objet, corps = texte_rappel(rdv)
        try:
            EmailMessage(subject=objet, body=corps, from_email=settings.DEFAULT_FROM_EMAIL,
                         to=[rdv.beneficiaire.email]).send()
        except Exception:
            # Une adresse en erreur ne doit pas bloquer les autres ; pas de nom ni d'adresse dans le journal (RGPD)
            logger.exception("Rappel non envoyé pour le rendez-vous %s", rdv.pk)
            continue
        rdv.rappel_envoye_le = timezone.now()
        rdv.save(update_fields=["rappel_envoye_le"])
        n += 1
    return n
