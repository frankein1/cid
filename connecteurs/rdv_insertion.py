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

# connecteurs/rdv_insertion.py
"""
Passerelle rdv-insertion (GIP Plateforme de l'inclusion) — PRÉSENTE MAIS DÉSACTIVÉE PAR DÉFAUT.

rdv-insertion convoque les allocataires du RSA à leurs RDV d'orientation et d'accompagnement (invitations
SMS / courriel, prise de RDV en ligne, relances). Il ne fait pas de suivi social : CID garde le dossier,
rdv-insertion les convocations. La passerelle évite la double saisie dans les deux sens.

1. Réception (Réglages → « Recevoir les avis ») : rdv-insertion envoie un avis signé à chaque RDV ou
   invitation créé, modifié ou supprimé. CID rattache chaque participant à sa fiche et l'affiche dans le
   parcours RSA (date, motif, venu / absent / excusé…). Sans fiche retrouvée, l'avis attend un rapprochement
   manuel sur la page d'état.
2. Invitation (Réglages → « Inviter depuis CID ») : depuis le parcours RSA, l'agent invite l'usager ;
   CID appelle POST /api/v1/organisations/{id}/users/create_and_invite avec l'identité, les coordonnées
   et le code CID (identifiant interne au Département), et ajoute le référent RSA comme référent.

Ce que l'API publique ne donne pas (décembre 2026) : les orientations et les contrats (CER) saisis dans
rdv-insertion. Ils ne sortent que par l'API réservée à la Plateforme de l'inclusion. À demander à l'équipe.

Référence : code source https://github.com/gip-inclusion/rdv-insertion (docs/api/description.md,
swagger/v1/api.json, app/jobs/outgoing_webhooks/send_webhook_job.rb).

Variables d'environnement (secrets, jamais en base) :
  RDVI_SECRET_AVIS          secret partagé convenu avec l'équipe rdv-insertion (signature HMAC des avis)
  RDVI_AGENT_EMAIL          compte de service (agent RDV-Solidarités) utilisé pour les invitations
  RDVI_AGENT_MOT_DE_PASSE   son mot de passe
  RDVI_URL, RDVI_RDVS_URL   (facultatif) adresses rdv-insertion / RDV-Solidarités si autres que démo / production
"""
import hashlib
import hmac
import json
import logging
import os
from datetime import datetime, timedelta

import requests
from django.core.cache import cache
from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime

from core.phonetique import norme

from .models import (
    AppelRdvInsertion,
    AvisRdvInsertion,
    InvitationRdvInsertion,
    LienUsagerRdvInsertion,
    MdsRdvInsertion,
    ParametresRdvInsertion,
    ParticipationRdvInsertion,
)

logger = logging.getLogger(__name__)

DELAI = 20                 # secondes
CLE_CACHE = "rdvi:jetons"
DUREE_JETONS = 23 * 3600   # les jetons RDV-Solidarités durent 24 h
ADRESSES = {
    ParametresRdvInsertion.DEMO: ("https://demo.rdv-insertion.fr", "https://demo.rdv-solidarites.fr"),
    ParametresRdvInsertion.PRODUCTION: ("https://www.rdv-insertion.fr", "https://www.rdv-solidarites.fr"),
}


class RdvInsertionErreur(Exception):
    """Erreur lisible par l'agent."""


# --- Configuration -----------------------------------------------------------
def configuration(p=None):
    p = p or ParametresRdvInsertion.get()
    rdvi, rdvs = ADRESSES.get(p.environnement, ADRESSES[ParametresRdvInsertion.DEMO])
    return {
        "parametres": p,
        "url": (os.environ.get("RDVI_URL", "").strip() or rdvi).rstrip("/"),
        "url_rdvs": (os.environ.get("RDVI_RDVS_URL", "").strip() or rdvs).rstrip("/"),
        "secret_avis": os.environ.get("RDVI_SECRET_AVIS", "").strip(),
        "email": os.environ.get("RDVI_AGENT_EMAIL", "").strip(),
        "mot_de_passe": os.environ.get("RDVI_AGENT_MOT_DE_PASSE", ""),
    }


def manques_reception(conf=None):
    conf = conf or configuration()
    m = []
    if not conf["parametres"].actif:
        m.append("cocher « Recevoir les avis de rdv-insertion » dans les réglages")
    if not conf["secret_avis"]:
        m.append("variable RDVI_SECRET_AVIS (secret convenu avec l'équipe rdv-insertion)")
    return m


def manques_invitations(conf=None):
    conf = conf or configuration()
    p = conf["parametres"]
    m = []
    if not p.invitations_actives:
        m.append("cocher « Inviter depuis CID » dans les réglages")
    if not conf["email"] or not conf["mot_de_passe"]:
        m.append("variables RDVI_AGENT_EMAIL et RDVI_AGENT_MOT_DE_PASSE (compte de service)")
    if not p.organisation_defaut and not MdsRdvInsertion.objects.exists():
        m.append("organisation rdv-insertion par défaut ou par structure")
    return m


def reception_active():
    return not manques_reception()


def invitations_actives():
    return not manques_invitations()


def _tracer(action, reussi, code=None, message="", user=None, beneficiaire=None):
    try:
        AppelRdvInsertion.objects.create(action=action, reussi=reussi, code_http=code, message=message[:300],
                                         utilisateur=user, beneficiaire=beneficiaire)
    except Exception:   # la traçabilité ne doit jamais bloquer l'agent
        logger.exception("rdvi: traçabilité impossible")


# --- 1. Réception des avis ------------------------------------------------------
def signature_valide(corps_brut, signature, secret=None):
    """X-RDVI-Signature = HMAC SHA-256 hexadécimal du corps, avec le secret partagé."""
    secret = secret if secret is not None else configuration()["secret_avis"]
    if not secret or not signature:
        return False
    attendu = hmac.new(secret.encode(), corps_brut, hashlib.sha256).hexdigest()
    return hmac.compare_digest(attendu, signature.strip().lower())


def _date(texte):
    if not texte:
        return None
    d = parse_datetime(str(texte))
    if d is None:
        j = parse_date(str(texte))
        if j is None:
            return None
        d = datetime(j.year, j.month, j.day)
    return d if timezone.is_aware(d) else timezone.make_aware(d)


def _usager_min(u):
    """Ce qu'on garde de l'usager reçu : de quoi le reconnaître, rien de plus (pas d'adresse ni de contact)."""
    return {k: u.get(k) for k in ("first_name", "last_name", "birth_date", "affiliation_number",
                                  "department_internal_id") if u.get(k)}


def rapprocher(u):
    """
    Fiche CID de l'usager rdv-insertion u (dict), ou None. Dans l'ordre :
    lien déjà connu → code CID (identifiant interne) → NIR → n° CAF + date de naissance
    → nom + prénom + date de naissance. Une correspondance n'est retenue que si elle est unique.
    """
    from beneficiaire.models import Beneficiaire
    if not u:
        return None
    lien = LienUsagerRdvInsertion.objects.filter(usager_id=u.get("id")).select_related("beneficiaire").first() \
        if u.get("id") else None
    if lien:
        return lien.beneficiaire
    qs = Beneficiaire.objects.all()
    naissance = parse_date(str(u.get("birth_date") or "")) if u.get("birth_date") else None
    essais = []
    if u.get("department_internal_id"):
        essais.append(qs.filter(code_interne=str(u["department_internal_id"]).strip()))
    nir = "".join(c for c in str(u.get("nir") or "") if c.isalnum()).upper()
    if len(nir) >= 13:
        essais.append(qs.filter(nir__istartswith=nir[:13]))
    if u.get("affiliation_number") and naissance:
        essais.append(qs.filter(numero_caf=str(u["affiliation_number"]).strip(), date_naissance=naissance))
    if naissance and u.get("last_name") and u.get("first_name"):
        nom, prenom = norme(u["last_name"]), norme(u["first_name"])
        essais.append([b for b in qs.filter(date_naissance=naissance)
                       if norme(b.prenom) == prenom and nom in (norme(b.nom), norme(b.nom_naissance))])
    for essai in essais:
        trouves = list(essai[:2])
        if len(trouves) == 1:
            return trouves[0]
    return None


def _lier(beneficiaire, usager_id):
    """Mémorise la correspondance (sans écraser un lien existant différent)."""
    if not beneficiaire or not usager_id:
        return
    if LienUsagerRdvInsertion.objects.filter(usager_id=usager_id).exists():
        return
    LienUsagerRdvInsertion.objects.update_or_create(beneficiaire=beneficiaire, defaults={"usager_id": usager_id})


def _categorie(motif):
    c = (motif or {}).get("motif_category") or {}
    return c.get("short_name") or "", c.get("name") or ""


@transaction.atomic
def traiter_rdv(data, evenement):
    """Un avis « Rdv » : une ligne par participation (un RDV collectif a plusieurs participants)."""
    rdv_id = data["id"]
    motif = data.get("motif") or {}
    categorie, categorie_nom = _categorie(motif)
    lieu = data.get("lieu") or {}
    agents = ", ".join(f"{a.get('first_name', '')} {(a.get('last_name') or '').upper()}".strip()
                       for a in data.get("agents") or [])
    debut = _date(data.get("starts_at"))
    supprime = evenement == "destroyed"
    participations = data.get("participations")
    if participations is None:   # charge utile réduite : on reconstitue à partir des usagers
        participations = [{"id": None, "status": data.get("status"), "user": u} for u in data.get("users") or []]
    vus = []
    for p in participations:
        u = p.get("user") or {}
        pid = p.get("id")
        if pid is None:
            continue
        ligne = ParticipationRdvInsertion.objects.select_for_update().filter(participation_id=pid).first()
        if ligne is None and debut is None:
            continue
        ligne = ligne or ParticipationRdvInsertion(participation_id=pid, debut=debut)
        ligne.rdv_id, ligne.rdv_uuid = rdv_id, data.get("uuid") or ligne.rdv_uuid
        ligne.debut = debut or ligne.debut
        ligne.duree_minutes = data.get("duration_in_min") or ligne.duree_minutes
        ligne.motif = (motif.get("name") or ligne.motif)[:150]
        ligne.categorie, ligne.categorie_nom = categorie or ligne.categorie, categorie_nom or ligne.categorie_nom
        ligne.lieu = (" – ".join(x for x in (lieu.get("name"), lieu.get("address")) if x) or data.get("address")
                      or ligne.lieu or "")[:255]
        ligne.agents = agents[:255] or ligne.agents
        ligne.collectif = bool(motif.get("collectif"))
        ligne.statut = "revoked" if supprime else (p.get("status") or "unknown")
        ligne.pris_par = (p.get("created_by") or data.get("created_by") or "")[:20]
        ligne.annule_le = _date(data.get("cancelled_at"))
        ligne.supprime = supprime
        _rattacher(ligne, u)
        ligne.save()
        inscrire_agenda(ligne)
        vus.append(pid)
    if supprime or data.get("participations") is not None:
        # RDV supprimé, ou participant retiré d'un RDV collectif (il n'apparaît plus) : annulé
        for ligne in ParticipationRdvInsertion.objects.filter(rdv_id=rdv_id).exclude(participation_id__in=vus):
            ligne.statut = "revoked"
            ligne.supprime = ligne.supprime or supprime
            ligne.save(update_fields=["statut", "supprime", "date_maj"])
            inscrire_agenda(ligne)


def _rattacher(ligne, u):
    ligne.usager_id = u.get("id") or ligne.usager_id
    ligne.usager = _usager_min(u) or ligne.usager
    if ligne.beneficiaire_id is None:
        b = rapprocher(u)
        if b:
            ligne.beneficiaire = b
            _lier(b, u.get("id"))
    ligne.a_rapprocher = ligne.beneficiaire_id is None


@transaction.atomic
def traiter_invitation(data, evenement):
    u = data.get("user") or {}
    ligne = InvitationRdvInsertion.objects.select_for_update().filter(invitation_id=data["id"]).first() \
        or InvitationRdvInsertion(invitation_id=data["id"])
    ligne.format = (data.get("format") or ligne.format)[:10]
    categorie, categorie_nom = _categorie({"motif_category": data.get("motif_category")})
    ligne.categorie, ligne.categorie_nom = categorie or ligne.categorie, categorie_nom or ligne.categorie_nom
    ligne.envoyee_le = _date(data.get("created_at")) or ligne.envoyee_le
    ligne.expire_le = _date(data.get("expires_at"))
    ligne.cliquee = bool(data.get("clicked"))
    ligne.statut_remise = (data.get("delivery_status") or "")[:20]
    ligne.supprimee = evenement == "destroyed"
    _rattacher(ligne, u)
    ligne.save()


def recevoir_avis(corps_brut):
    """Enregistre l'avis puis le traite. Renvoie l'AvisRdvInsertion (traite=True si tout s'est bien passé)."""
    purger_avis()
    try:
        d = json.loads(corps_brut)
    except ValueError:
        return AvisRdvInsertion.objects.create(erreur="Avis illisible (JSON invalide).")
    meta, data = d.get("meta") or {}, d.get("data") or {}
    avis = AvisRdvInsertion.objects.create(
        modele=str(meta.get("model", ""))[:40], evenement=str(meta.get("event", ""))[:20],
        objet_id=data.get("id") if isinstance(data.get("id"), int) else None, corps=d)
    try:
        if avis.modele == "Rdv":
            traiter_rdv(data, avis.evenement)
        elif avis.modele == "Invitation":
            traiter_invitation(data, avis.evenement)
        avis.traite = True
    except Exception as e:   # l'avis reste consultable pour reprise
        logger.exception("rdvi: avis non traité")
        avis.erreur = f"{type(e).__name__} : {e}"[:500]
    avis.save(update_fields=["traite", "erreur"])
    return avis


# --- Agenda CID du référent ---------------------------------------------------------
STATUTS_AGENDA = {"unknown": "RESERVE", "seen": "VENU_RECU", "noshow": "ABSENT",
                  "excused": "ANNULE_USAGER", "revoked": "ANNULE_MDS"}


def referent_de(b):
    """Agent qui gère la personne : référent de la fiche, sinon référent de son dernier contrat RSA."""
    if b.referent_mds_id:
        return b.referent_mds
    contrat = b.contrats_insertion.exclude(referent=None).select_related("referent").order_by("-pk").first()
    return contrat.referent if contrat else None


def inscrire_agenda(ligne):
    """
    Inscrit (ou met à jour) le RDV dans l'agenda CID du référent de la personne : date, heure, statut.
    Rien tant que la personne n'est pas rattachée ou n'a pas de référent. Un RDV déjà annulé à sa première
    réception n'est pas inscrit. rdv-insertion envoie lui-même ses rappels : CID n'en envoie pas un second.
    """
    from planning.models import CreneauRdv, HistoriqueCreneau
    b = ligne.beneficiaire
    creneau = CreneauRdv.objects.filter(pk=ligne.creneau_id).first() if ligne.creneau_id else None
    statut = STATUTS_AGENDA.get(ligne.statut, "RESERVE")
    nouveau = creneau is None
    a_transmettre = False
    if creneau is None:
        referent = referent_de(b) if b else None
        if referent is None or statut != "RESERVE":
            return None
        # Référent en absence longue (règles « exclusif ») : RDV sans agent, le cadre décide qui le traite
        from planning import referent as regles
        if regles.ParametresReferent.get().exclusif and regles.absence(referent, timezone.localdate(ligne.debut)):
            referent, a_transmettre = None, True
        creneau = CreneauRdv(agent=referent, beneficiaire=b, mds=b.mds, statut="DISPONIBLE",
                             nature="PARTENAIRE", domaine="INSERTION", modalite="AUTRE",
                             date_reservation=timezone.now(), rappel_envoye_le=timezone.now())
    debut = timezone.localtime(ligne.debut)
    fin = timezone.localtime(ligne.debut + timedelta(minutes=ligne.duree_minutes or 30))
    ancien = creneau.statut
    creneau.date, creneau.heure_debut, creneau.heure_fin = debut.date(), debut.time(), fin.time()
    creneau.duree_minutes = ligne.duree_minutes or 30
    creneau.statut = statut
    creneau.lieu_precis = ligne.lieu[:200]
    titre = ligne.categorie_nom or ligne.motif or "RDV"
    creneau.description = (f"{titre} — rdv-insertion" + (f" · {ligne.motif}" if ligne.motif and ligne.motif != titre
                                                        else "") + (f" · avec {ligne.agents}" if ligne.agents else ""))
    creneau.save()
    if ancien != creneau.statut:
        HistoriqueCreneau.objects.create(creneau=creneau, action="MODIFICATION", utilisateur=None,
                                         commentaire=f"rdv-insertion : {ancien} → {creneau.statut}")
    if ligne.creneau_id != creneau.pk:
        ligne.creneau = creneau
        ParticipationRdvInsertion.objects.filter(pk=ligne.pk).update(creneau=creneau)
    if nouveau and a_transmettre:
        regles.transmettre(b, regles.DemandeCadre.RDV_INSERTION, creneau.description, creneau=creneau)
    return creneau


def rattacher_manuellement(ligne, beneficiaire):
    """Rapprochement fait par un administrateur : s'applique aussi aux autres lignes du même usager."""
    ligne.beneficiaire, ligne.a_rapprocher = beneficiaire, False
    ligne.save(update_fields=["beneficiaire", "a_rapprocher", "date_maj"])
    if ligne.usager_id:
        _lier(beneficiaire, ligne.usager_id)
        for modele in (ParticipationRdvInsertion, InvitationRdvInsertion):
            modele.objects.filter(usager_id=ligne.usager_id, beneficiaire__isnull=True).update(
                beneficiaire=beneficiaire, a_rapprocher=False)
    for p in ParticipationRdvInsertion.objects.filter(beneficiaire=beneficiaire, creneau__isnull=True):
        inscrire_agenda(p)


def purger_avis(jours=30):
    """Les avis bruts contiennent des données personnelles : effacés au bout de 30 jours."""
    n, _ = AvisRdvInsertion.objects.filter(recu_le__lt=timezone.now() - timedelta(days=jours)).delete()
    return n


# --- 2. Appels à l'API -------------------------------------------------------------
class Client:
    """Appels authentifiés : jetons RDV-Solidarités du compte de service (access-token, client, uid)."""

    def __init__(self, conf=None):
        self.conf = conf or configuration()

    def _connexion(self, forcer=False):
        jetons = None if forcer else cache.get(CLE_CACHE)
        if jetons:
            return jetons
        c = self.conf
        if not c["email"] or not c["mot_de_passe"]:
            raise RdvInsertionErreur("Compte de service rdv-insertion non renseigné.")
        try:
            r = requests.post(f"{c['url_rdvs']}/api/v1/auth/sign_in", timeout=DELAI,
                              json={"email": c["email"], "password": c["mot_de_passe"]})
        except requests.RequestException as e:
            _tracer("CONNEXION", False, message="RDV-Solidarités ne répond pas")
            raise RdvInsertionErreur("RDV-Solidarités ne répond pas.") from e
        if r.status_code != 200 or not r.headers.get("access-token"):
            _tracer("CONNEXION", False, r.status_code, "connexion refusée")
            raise RdvInsertionErreur(f"Connexion du compte de service refusée ({r.status_code}).")
        jetons = {k: r.headers.get(k) for k in ("access-token", "client", "uid")}
        cache.set(CLE_CACHE, jetons, DUREE_JETONS)
        _tracer("CONNEXION", True, r.status_code)
        return jetons

    def appel(self, methode, chemin, **kw):
        """Renvoie (code HTTP, corps JSON). Reconnecte une fois si les jetons ont expiré."""
        for essai in (0, 1):
            entetes = {**self._connexion(forcer=bool(essai)), "Accept": "application/json"}
            try:
                r = requests.request(methode, f"{self.conf['url']}{chemin}", headers=entetes, timeout=DELAI, **kw)
            except requests.RequestException as e:
                raise RdvInsertionErreur("rdv-insertion ne répond pas.") from e
            if r.status_code == 401 and essai == 0:
                continue
            try:
                corps = r.json()
            except ValueError:
                corps = {}
            return r.status_code, corps
        return r.status_code, {}

    def departement(self, numero):
        code, corps = self.appel("GET", f"/api/v1/departments/{numero}")
        _tracer("DEPARTEMENT", code == 200, code)
        if code != 200:
            raise RdvInsertionErreur(f"Lecture du Département refusée ({code}).")
        return corps.get("department") or corps

    def rdv(self, uuid):
        code, corps = self.appel("GET", f"/api/v1/rdvs/{uuid}")
        _tracer("LECTURE_RDV", code == 200, code)
        if code != 200:
            raise RdvInsertionErreur(f"Lecture du RDV refusée ({code}).")
        return corps.get("rdv") or corps


def organisation_de(beneficiaire, p=None):
    p = p or ParametresRdvInsertion.get()
    lien = MdsRdvInsertion.objects.filter(mds_id=beneficiaire.mds_id).first() if beneficiaire.mds_id else None
    return lien.organisation_id if lien else p.organisation_defaut


def charge_usager(b, categorie, p=None):
    """Ce que CID envoie : identité, coordonnées, n° CAF, NIR, code CID, référent. Rien sur la situation sociale."""
    p = p or ParametresRdvInsertion.get()
    tel = (b.telephone_mobile or b.telephone_fixe or "").strip()
    u = {
        "first_name": b.prenom, "last_name": b.nom, "title": "madame" if b.civilite == "MME" else "monsieur",
        "birth_date": b.date_naissance.isoformat() if b.date_naissance else None,
        "birth_name": b.nom_naissance or None, "role": "demandeur",
        "address": " ".join(x for x in (b.adresse, b.code_postal, b.ville) if x).strip() or None,
        "email": b.email or None, "phone_number": tel or None,
        "affiliation_number": b.numero_caf or None, "nir": (b.nir or "").replace(" ", "") or None,
        "france_travail_id": b.numero_france_travail or None,
        "invitation": {"motif_category": {"short_name": categorie}},
    }
    if p.transmettre_code_interne and b.code_interne:
        u["department_internal_id"] = b.code_interne
    referent = getattr(b, "referent_mds", None)
    if referent and referent.email:
        u["referents_to_add"] = [{"email": referent.email}]
    return {k: v for k, v in u.items() if v is not None}


def inviter(beneficiaire, user, categorie=None, client=None):
    """
    Crée (ou retrouve) l'usager dans rdv-insertion et l'invite à prendre RDV, par SMS et/ou courriel.
    Renvoie la liste des formats d'invitation envoyés. Lève RdvInsertionErreur avec un message lisible.
    """
    conf = configuration()
    if manques_invitations(conf):
        raise RdvInsertionErreur("Les invitations rdv-insertion ne sont pas activées.")
    p = conf["parametres"]
    categorie = categorie or p.categorie_defaut
    org = organisation_de(beneficiaire, p)
    if not org:
        raise RdvInsertionErreur("Aucune organisation rdv-insertion pour cette structure.")
    if not (beneficiaire.email or beneficiaire.telephone_mobile):
        raise RdvInsertionErreur("Ni courriel ni téléphone mobile sur la fiche : rdv-insertion ne pourrait pas "
                                 "envoyer l'invitation.")
    client = client or Client(conf)
    code, corps = client.appel("POST", f"/api/v1/organisations/{org}/users/create_and_invite",
                               json={"user": charge_usager(beneficiaire, categorie, p)})
    if code == 200 and corps.get("success"):
        u = corps.get("user") or {}
        if u.get("id"):
            LienUsagerRdvInsertion.objects.filter(usager_id=u["id"]).exclude(beneficiaire=beneficiaire).delete()
            LienUsagerRdvInsertion.objects.update_or_create(beneficiaire=beneficiaire, defaults={"usager_id": u["id"]})
        formats = [i.get("format") for i in corps.get("invitations") or [] if i.get("format")]
        _tracer("INVITATION", True, code, ", ".join(formats), user, beneficiaire)
        return formats
    erreurs = corps.get("errors") or []
    texte = "; ".join(e.get("error_details", str(e)) if isinstance(e, dict) else str(e) for e in erreurs)
    if code == 429:
        texte = "trop de demandes, réessayer dans un instant"
    _tracer("INVITATION", False, code, texte, user, beneficiaire)
    raise RdvInsertionErreur(f"Invitation refusée par rdv-insertion ({code}){' : ' + texte if texte else ''}.")


# --- 3. Affichage dans le parcours RSA ---------------------------------------------
def pour_beneficiaire(b):
    """Contexte du bloc « rdv-insertion » du parcours RSA (None si la passerelle n'a jamais servi)."""
    conf = configuration()
    p = conf["parametres"]
    rdvs = list(ParticipationRdvInsertion.objects.filter(beneficiaire=b)[:20])
    invitations = list(InvitationRdvInsertion.objects.filter(beneficiaire=b, supprimee=False)[:10])
    if not (p.actif or p.invitations_actives or rdvs or invitations):
        return None
    return {"rdvs": rdvs, "invitations": invitations, "peut_inviter": invitations_actives(),
            "categories": ParametresRdvInsertion.CATEGORIES, "categorie_defaut": p.categorie_defaut,
            "url": conf["url"]}
