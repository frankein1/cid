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
# logement/services/envoi.py
"""Envoi des dossiers depuis CID : par mail (papier évité) ou imprimé pour un envoi papier ; compteur de pages.

La statistique est collective (« nous avons économisé N pages par rapport aux anciens usages ») : par MDS et pour
le Département, jamais par agent (choix de Fred, 8/11/2026)."""
import csv
import io

from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.core.mail import EmailMessage
from django.db.models import Count, Sum

from logement.models import EnvoiDossier


def pages_a4(pdf):
    """Pages d'un PDF en équivalent A4 : une page A3 (ou plus grande) compte pour deux."""
    from pypdf import PdfReader
    try:
        n = 0
        for page in PdfReader(io.BytesIO(pdf)).pages:
            l, h = float(page.mediabox.width), float(page.mediabox.height)
            n += 2 if l * h > 600 * 850 * 1.5 else 1
        return n
    except Exception:
        return 0


def contenu_document(doc):
    """(nom de fichier, octets) d'un document de la GED, ou None s'il n'est plus disponible."""
    from ged.storage import SeaweedFSStorage
    version = doc.versions.first()
    fid = version.seaweedfs_id if version else doc.seaweedfs_id
    extension = version.extension if version else doc.extension
    if not fid:
        return None
    try:
        f = SeaweedFSStorage().open(fid)
        octets = f.read()
        f.close()
    except Exception:
        return None
    return f"{doc.titre}.{extension}", octets


def pages_document(doc):
    c = contenu_document(doc)
    if not c:
        return 1
    nom, octets = c
    return (pages_a4(octets) or 1) if nom.lower().endswith('.pdf') else 1


def regle(code):
    """Minimum de pages du type de dossier (fichier CSV importé), ou None s'il n'existe pas encore."""
    from logement.models import ReglePagesEnvoi
    return ReglePagesEnvoi.objects.filter(code=code).first()


def compter(code, pages_dossier, pages_pieces):
    """(pages du dossier, pages des pièces jointes) comptées : le plus grand entre le minimum du CSV et le réel.
    Un type absent du CSV ne compte que le réel."""
    r = regle(code)
    min_dossier, min_pieces = (r.pages_dossier, r.pages_pieces_jointes) if r else (0, 0)
    return max(min_dossier, pages_dossier), max(min_pieces, pages_pieces)


COLONNES_REGLES = ('code', 'libelle', 'pages_dossier', 'pages_pieces_jointes')


def importer_regles(texte):
    """Importe le minimum de pages par type depuis le texte d'un CSV (séparateur « ; »). Une ligne existante est mise
    à jour, une nouvelle créée ; les autres lignes ne sont pas supprimées. Retourne (créés, mis à jour) ; lève
    ValueError avec un message lisible si le fichier est invalide (rien n'est alors enregistré)."""
    from logement.models import ReglePagesEnvoi
    lignes = list(csv.DictReader(io.StringIO(texte), delimiter=';'))
    if not lignes or any(c not in lignes[0] for c in COLONNES_REGLES):
        raise ValueError("En-tête attendu : " + ";".join(COLONNES_REGLES))
    valides = []
    for n, ligne in enumerate(lignes, start=2):
        try:
            code = ligne['code'].strip().upper()
            dossier, pieces = int(ligne['pages_dossier']), int(ligne['pages_pieces_jointes'])
            if not code or min(dossier, pieces) < 0:
                raise ValueError
        except (ValueError, TypeError, AttributeError):
            raise ValueError(f"Ligne {n} invalide : code vide ou pages non entières positives.")
        valides.append((code, ligne['libelle'].strip(), dossier, pieces))
    crees = maj = 0
    for code, libelle, dossier, pieces in valides:
        _, cree = ReglePagesEnvoi.objects.update_or_create(code=code, defaults={
            'libelle': libelle, 'pages_dossier': dossier, 'pages_pieces_jointes': pieces})
        crees, maj = crees + cree, maj + (not cree)
    return crees, maj


def pages_documents(documents):
    """Pages réelles de documents de la GED (pièces jointes)."""
    return sum(pages_document(d) for d in documents)


def lettre_mds(mds):
    from mds.models import MDS
    return "MDSP" if mds and mds.type_mds == MDS.PROXIMITE else "MDST"


def objet_mail(mds, intitule, personne):
    """Ex. « MDST - Port-de-Bouc - Fiche saisine rapport social et justificatifs pour COPP - DUPONT Jeanne ».
    `personne` : l'usager, ou directement le nom à afficher (ménage pas encore connu de CID)."""
    nom = personne if isinstance(personne, str) else f"{personne.nom.upper()} {personne.prenom}"
    return f"{lettre_mds(mds)} - {mds.ville if mds else ''} - {intitule} - {nom}"


def mail_configure():
    """La messagerie sortante de CID est-elle réglée (variables EMAIL_* sur le serveur) ? Sinon, l'agent envoie
    depuis sa propre messagerie et confirme l'envoi."""
    return 'dummy' not in settings.EMAIL_BACKEND


def enregistrer(obj, code, mds, mode, pages_dossier, pages_pieces, libelle=None):
    """Enregistre un envoi. `code` : type de dossier (AFASE, FSL, COPP…) ; pages réelles en entrée, comptées ensuite
    avec le minimum du CSV. La nature affichée est le libellé du CSV, sinon `libelle`, sinon le code."""
    pages_dossier, pages_pieces = compter(code, pages_dossier, pages_pieces)
    r = regle(code)
    return EnvoiDossier.objects.create(content_type=ContentType.objects.get_for_model(obj), object_id=obj.pk,
                                       nature=r.libelle if r else (libelle or code), mds=mds, mode=mode,
                                       pages_dossier=pages_dossier, pages_pieces=pages_pieces,
                                       pages=pages_dossier + pages_pieces)


def envoyer_mail(destinataires, objet, message, pdf, nom_pdf, documents, reply_to=None):
    """Envoie le PDF et les pièces de la GED ; retourne la liste des pièces jointes réellement attachées."""
    m = EmailMessage(subject=objet, body=message, from_email=settings.DEFAULT_FROM_EMAIL, to=destinataires,
                     reply_to=[reply_to] if reply_to else None)
    if pdf:
        m.attach(nom_pdf, pdf, 'application/pdf')
    jointes = []
    for doc in documents:
        c = contenu_document(doc)
        if c:
            m.attach(c[0], c[1])
            jointes.append(doc)
    m.send(fail_silently=False)
    return jointes


def papier_evite(mds=None):
    """{'pages_evitees', 'envois_mail', 'envois_imprimes', 'pages_imprimees', 'par_nature': [...], 'par_mds': [...]}"""
    qs = EnvoiDossier.objects.all()
    if mds is not None:
        qs = qs.filter(mds=mds)
    mail = qs.filter(mode=EnvoiDossier.MAIL)
    imp = qs.filter(mode=EnvoiDossier.IMPRIME)
    return {
        'pages_evitees': mail.aggregate(n=Sum('pages'))['n'] or 0,
        'envois_mail': mail.count(),
        'envois_imprimes': imp.count(),
        'pages_imprimees': imp.aggregate(n=Sum('pages'))['n'] or 0,
        'par_nature': list(qs.values('nature', 'mode').annotate(n=Count('id'), pages=Sum('pages')).order_by('nature', 'mode')),
        'par_mds': list(mail.values('mds__nom').annotate(pages=Sum('pages'), n=Count('id')).order_by('-pages')),
    }
