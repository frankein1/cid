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

# ged/droits.py
"""
Qui peut lire, qui peut modifier ou supprimer un document de la GED (règles de Fred, 2/1/2027).

Documents d'un usager
- LIRE : les agents de la structure (MDS) de l'usager. Après un changement de site, ceux de l'ancien site gardent
  la lecture des documents qui existaient au moment du transfert.
- Les agents des autres structures ne voient rien, sauf s'ils sont NOMMÉS : binôme d'une IP en cours sur la famille,
  référent d'une situation d'adulte vulnérable en cours, ou « agent autorisé » sur le document (suivi conjoint).
- MODIFIER, REMPLACER, SUPPRIMER : l'agent en charge (référent social de l'usager) et les cadres de sa structure
  actuelle. Sans référent désigné : l'agent qui a déposé le document. Les documents de décision (AFASE, CAP, recours) :
  les cadres seulement. Dossier archivé : personne.
- CONFIDENTIALITÉ, en plus : « Nominatif » = agents autorisés, auteur du dépôt et cadres ; « Direction » = cadres.

Service AFASE (contrôle) : le PDF de la décision validée par le cadre, jamais les pièces annexes.
Pièces d'une IP, d'une relation usager, d'un message : elles suivent les droits de l'IP, de la demande, du message.
"""
from django.contrib.contenttypes.models import ContentType
from django.db.models import Exists, OuterRef, Q

PIECES_DE_DECISION = ("DECISION", "DECISION_RECOURS", "REMISE_CAP")


def _est_usager(objet):
    from beneficiaire.models import Beneficiaire
    return isinstance(objet, Beneficiaire)


def _confidentialite(user):
    """Filtre de confidentialité, pour un agent qui a accès au dossier."""
    if user.a_la_capacite("peut_valider"):
        return Q()
    return (Q(confidentialite__in=("PUBLIC", "RESTREINT"))
            | Q(confidentialite="CONFIDENTIEL", uploaded_by=user))


def _usagers_suivis_en_commun(user):
    """Usagers des IP et des situations d'adultes vulnérables en cours où l'agent est nommé."""
    from adultevul.models import STATUTS_OUVERTS as AV_OUVERTS, SituationAdulteVulnerable
    from protection_enfance.models.m_ip import STATUTS_OUVERTS as IP_OUVERTS, AdulteIP, EnfantIP, InformationPreoccupante
    ips = InformationPreoccupante.objects.filter(Q(binome_1=user) | Q(binome_2=user), statut__in=IP_OUVERTS)
    av = SituationAdulteVulnerable.objects.filter(cellule__referents=user, statut__in=AV_OUVERTS)
    return (Q(object_id__in=ips.filter(famille__isnull=False).values("famille_id"))
            | Q(object_id__in=AdulteIP.objects.filter(ip__in=ips, beneficiaire__isnull=False).values("beneficiaire_id"))
            | Q(object_id__in=EnfantIP.objects.filter(ip__in=ips, beneficiaire__isnull=False).values("beneficiaire_id"))
            | Q(object_id__in=av.filter(famille__isnull=False).values("famille_id")))


def documents_usagers(user):
    """Documents rattachés à un usager que l'agent peut lire (liste de la GED, fiche, messagerie, envois)."""
    from beneficiaire.models import Beneficiaire, LienFamilial, TransfertMDS
    from mds.models import UserMDSProfile

    from .models import DocumentGED
    docs = DocumentGED.objects.filter(content_type=ContentType.objects.get_for_model(Beneficiaire))
    if user.is_superuser:
        return docs
    docs = docs.filter(object_id__in=Beneficiaire.objects.values("pk"))      # sans les dossiers archivés (RGPD)
    if user.a_la_capacite("peut_administrer"):
        return docs

    nomme = Q(pk__in=user.documents_speciaux.exclude(confidentialite="TRES_CONFIDENTIEL").values("pk"))
    acces = _usagers_suivis_en_commun(user)
    if user.a_la_capacite("peut_voir"):
        mds = UserMDSProfile.objects.filter(user=user, actif=True).values("mds_id")
        # Usager sans MDS : suivi par la MDS d'un membre de sa famille (même règle que Beneficiaire.peut_etre_vu_par)
        famille = LienFamilial.objects.filter(Q(personne_a=OuterRef("pk"), personne_b__mds_id__in=mds)
                                              | Q(personne_b=OuterRef("pk"), personne_a__mds_id__in=mds))
        acces |= Q(object_id__in=Beneficiaire.objects.filter(mds_id__in=mds).values("pk"))
        acces |= Q(object_id__in=Beneficiaire.objects.filter(mds__isnull=True).filter(Exists(famille)).values("pk"))
        acces |= Q(Exists(TransfertMDS.objects.filter(beneficiaire_id=OuterRef("object_id"), mds_origine_id__in=mds,
                                                      date_transfert__gte=OuterRef("date_creation"))))
    return docs.filter(nomme | (acces & _confidentialite(user)))


def documents_visibles(user):
    """Liste générale de la GED. Les pièces des IP, relations usagers et messages se lisent depuis leur dossier."""
    from .models import DocumentGED
    return DocumentGED.objects.all() if user.is_superuser else documents_usagers(user)


def _derogation_metier(user, document):
    """Services qui contrôlent ou paient, sans barrière de structure : seulement ce que leur mission demande."""
    from AidFi.models.m_generique import PieceJustificative
    pieces = PieceJustificative.objects.filter(document_ged=document)
    # Service AFASE : le PDF validé par le cadre, dans les dossiers qui lui ont été transmis ; pas les annexes
    if user.a_la_capacite("afase_controle") and pieces.filter(
            type_piece="DECISION", document_ged__type_document__code="AFASE_DECISION",
            demande__statut__in=("TRANSMISE_CONTROLE", "PAIEMENT_DEMANDE", "CLOTUREE"),
            demande__demandeafase__decision__date_transmission_controle__isnull=False).exists():
        return True
    # Inspecteur enfance-famille : pièces des AFASE des familles avec une mesure ASE (il décide)
    if user.a_la_capacite("ip_pief") and pieces.filter(
            demande__demandeafase__mesure_ase__in=("ENFANT_CONFIE", "ASSISTANCE_EDUCATIVE")).exclude(
            demande__statut="BROUILLON").exists():
        return True
    # Régie centrale : facture et RIB du tiers des régies d'urgence accordées
    return user.a_la_capacite("cap_regie_centrale") and pieces.filter(
        demande__statut__in=("TRANSMISE_PAIERIE", "CLOTUREE"), demande__demanderegie__isnull=False).exists()


def peut_lire(user, document):
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    objet = document.content_object
    if objet is None:
        return False                                   # dossier d'origine introuvable : pas d'accès par défaut

    # Pièce jointe d'un message sans usager : expéditeur, destinataire et copie des messages qui la joignent
    from messagerie.models import Message
    if isinstance(objet, Message):
        return any(user.pk in (m.expediteur_id, m.destinataire_id, m.copie_id)
                   for m in [objet, *document.messages_lies.all()])
    # Relation usager : habilitations de la demande (y compris avant sa notification à la MDS)
    if objet._meta.app_label == "ru":
        return bool(hasattr(objet, "peut_etre_vu_par") and objet.peut_etre_vu_par(user))
    from protection_enfance.models import InformationPreoccupante
    if isinstance(objet, InformationPreoccupante):
        return objet.peut_voir(user)

    if _derogation_metier(user, document):
        return True
    if _est_usager(objet):
        return documents_usagers(user).filter(pk=document.pk).exists()

    # Autre dossier : la MDS du dossier, puis la confidentialité
    if not user.peut_agir_sur_objet(objet, "peut_voir"):
        return False
    return type(document).objects.filter(_confidentialite(user) | Q(confidentialite="CONFIDENTIEL", agents_autorises=user),
                                         pk=document.pk).exists()


def peut_gerer(user, document, deja_lu=False):
    """Modifier, remplacer ou supprimer. deja_lu : le document est déjà affiché à l'agent (listes)."""
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    if not deja_lu and not peut_lire(user, document):
        return False
    objet = document.content_object
    if objet is None:
        return False
    auteur = document.uploaded_by_id is not None and document.uploaded_by_id == user.pk

    from messagerie.models import Message
    if isinstance(objet, Message):
        return auteur
    if objet._meta.app_label == "ru":
        from ru.services import est_cadre_mds, peut_gerer_sas
        return not objet.est_cloturee and bool(auteur or peut_gerer_sas(user) or est_cadre_mds(user, objet))
    from protection_enfance.models import InformationPreoccupante
    if isinstance(objet, InformationPreoccupante):
        return auteur or objet.peut_piloter(user)

    cadre = user.a_la_capacite("peut_valider")
    if not _est_usager(objet):
        return user.peut_agir_sur_objet(objet, "peut_voir") and (cadre or auteur)
    # Usager : la structure ACTUELLE seulement (l'ancien site et les agents nommés gardent la lecture)
    if objet.statut == "ARCHIVE" or not objet.peut_etre_vu_par(user):
        return False
    if cadre:
        return True
    from AidFi.models.m_generique import PieceJustificative
    if PieceJustificative.objects.filter(document_ged=document, type_piece__in=PIECES_DE_DECISION).exists():
        return False
    return objet.referent_mds_id == user.pk if objet.referent_mds_id else auteur
