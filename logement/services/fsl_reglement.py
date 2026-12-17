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


# logement/services/fsl_reglement.py
"""Lire une demande FSL avec le règlement de son gestionnaire (logement/models/m_reglement_fsl.py).

Deux usages :
  - donner au formulaire les listes du règlement (aides proposées, équipements, garanties, pièces) ;
  - calculer les « repères du règlement » : ressources et plafond, taux d'effort, reste à vivre, plafonds et
    fréquence de chaque aide (moteur commun core/plafonds.py).
Sans règlement saisi pour le gestionnaire, chaque fonction rend ce que CID faisait avant (listes de fsl.py).
"""

from datetime import date, datetime
from decimal import Decimal

from django.utils import timezone
from django.utils.text import slugify

from core.plafonds import Regle, controler, euros, montant, reste_disponible

from . import fsl

TROIS_DECIMALES = Decimal("0.1")


# ------------------------------------------------------------------------------------------- règlement
def reglement(demande):
    """Règlement en vigueur le jour de la création de la demande (gardé sur l'objet le temps de la requête)."""
    if not hasattr(demande, "_reglement_fsl"):
        from logement.models import ReglementFSL
        jour = timezone.localdate(demande.date_creation) if demande.date_creation else timezone.localdate()
        demande._reglement_fsl = ReglementFSL.en_vigueur(demande.gestionnaire, jour)
    return demande._reglement_fsl


def reglement_pour_gestionnaire(gestionnaire):
    from logement.models import ReglementFSL
    return ReglementFSL.en_vigueur(gestionnaire, timezone.localdate())


def nom_fonds(reg):
    return (reg.nom_fonds if reg else "") or "FSL"


def _lignes(texte):
    return [[x.strip() for x in ligne.split("|")] for ligne in (texte or "").splitlines() if ligne.strip()]


def aides(reg, type_aide):
    return [a for a in reg.aides.all() if a.type_aide == type_aide] if reg else []


def rubriques_acces(reg):
    """Aides proposées dans une demande d'accès : (code, libellé)."""
    catalogue = aides(reg, "ACCES")
    return [(a.code, a.libelle) for a in catalogue] if catalogue else list(fsl.PROPOSITION)


def equipements(reg):
    """(code, libellé, montant ou None)."""
    lignes = _lignes(reg.equipements) if reg else []
    if not lignes:
        return [(c, l, None) for c, l in fsl.EQUIPEMENTS]
    return [(slugify(l[0]).replace("-", "_") or f"eq{i}", l[0], montant(l[1]) if len(l) > 1 and l[1] else None)
            for i, l in enumerate(lignes)]


def garanties(reg):
    lignes = _lignes(reg.garanties) if reg else []
    if not lignes:
        return list(fsl.GARANTIES)
    return [("", "Pas de garantie de paiement")] + [(slugify(l[0]).replace("-", "_"), l[0]) for l in lignes]


def pieces(reg, type_aide):
    """Pièces du dossier : (code, libellé, condition) ; liste du règlement si elle est saisie."""
    champ = {"ACCES": "pieces_acces", "MAINTIEN": "pieces_maintien"}.get(type_aide, "pieces_fluides")
    lignes = _lignes(getattr(reg, champ, "")) if reg else []
    if not lignes:
        return fsl.liste_pieces(type_aide)
    return [(l[0], l[1] if len(l) > 1 else l[0], (l[2] or None) if len(l) > 2 else None) for l in lignes]


def seuil_administratif(reg):
    """Montant jusqu'auquel un agent administratif instruit (énergie, eau) ; None si le règlement ne le prévoit pas."""
    if reg is None:
        return Decimal(fsl.SEUIL_INSTRUCTION_ADMINISTRATIVE)
    return reg.seuil_instruction_administrative


def concordat(reg):
    """(concordat prévu ?, remise minimale du bailleur en % de la dette ou None)."""
    if reg is None:
        return True, Decimal(100) / 3
    return reg.concordat, (Decimal(reg.concordat_remise_min_pct) if reg.concordat_remise_min_pct else None)


# ------------------------------------------------------------------------------------------- foyer
def _age(texte, jour):
    try:
        n = datetime.strptime(texte, "%d/%m/%Y").date()
    except (TypeError, ValueError):
        return None
    return jour.year - n.year - ((jour.month, jour.day) < (n.month, n.day))


def foyer(dn, jour=None):
    """Composition utile aux barèmes : nombre de personnes, d'adultes, d'enfants, de moins de 14 ans."""
    jour = jour or date.today()
    lignes = [l for l in (dn.get("composition") or []) if l.get("nom") or l.get("prenom")] or [{"role": "DEMANDEUR"}]
    adultes = enfants = moins_14 = 0
    for l in lignes:
        age = _age(l.get("date_naissance"), jour)
        enfant = (age is not None and age < 18) or (age is None and l.get("role") == "ENFANT")
        enfants += enfant
        adultes += not enfant
        moins_14 += age is not None and age < 14 or (age is None and l.get("role") == "ENFANT")
    conjoint = any(l.get("role") == "CONJOINT" for l in lignes)
    return {"personnes": len(lignes), "adultes": adultes, "enfants": enfants, "moins_14": moins_14,
            "conjoint": conjoint}


def _table(table, cle):
    """Valeur d'un tableau {"1": …, "2": …, "supp": …} ; au-delà de la dernière ligne, + « supp » par personne."""
    table = table or {}
    if str(cle) in table:
        return montant(table[str(cle)])
    nombres = sorted(int(k) for k in table if str(k).isdigit())
    if not nombres or not isinstance(cle, int):
        return None
    dernier = nombres[-1]
    if cle < nombres[0]:
        return montant(table[str(nombres[0])])
    return montant(table[str(dernier)]) + montant(table.get("supp")) * (cle - dernier)


def unites_consommation(reg, f):
    b = (reg.bareme_ressources or {}) if reg else {}
    premier, plus14, moins14 = (montant(b.get("premier_adulte", 1)), montant(b.get("plus_14_ans", "0.5")),
                                montant(b.get("moins_14_ans", "0.3")))
    return premier + plus14 * (f["personnes"] - 1 - f["moins_14"]) + moins14 * f["moins_14"]


def _loyers(demande):
    dn = demande.donnees or {}
    lg = dn.get("logement_nouveau") if demande.type_aide == "ACCES" else dn.get("logement")
    lg = lg or {}
    return (montant(lg.get("loyer")), montant(lg.get("charges")) + montant(lg.get("garage")),
            montant(lg.get("al_previsionnel") or lg.get("al")) + montant(lg.get("rls")),
            (lg.get("chauffage_collectif") or dn.get("chauffage_collectif")) == "OUI", lg.get("typologie", ""))


# ------------------------------------------------------------------------------------------- repères
def _nombre(valeur):
    """1.70 → « 1,7 » ; 2 → « 2 »."""
    texte = format(Decimal(valeur).normalize(), "f")
    return texte.replace(".", ",")


def _repere(libelle, texte, alerte=None):
    return {"libelle": libelle, "texte": texte, "etat": "info" if alerte is None else ("alerte" if alerte else "ok")}


def reperes(demande, aujourd_hui=None):
    """Ce que le règlement dit de cette demande, ligne par ligne. État : ok (vert), alerte (orange), info."""
    reg = reglement(demande)
    if reg is None:
        return []
    jour = aujourd_hui or timezone.localdate()
    dn = demande.donnees or {}
    f = foyer(dn, jour)
    _, total = fsl.totaux_ressources(dn.get("ressources"))
    out = []

    # Ressources
    b = reg.bareme_ressources or {}
    if reg.methode_ressources == reg.TABLEAU:
        plafond = _table(b, f["personnes"])
        if plafond:
            out.append(_repere("Ressources", f"{euros(total)} € par mois pour un plafond de {euros(plafond)} € "
                                             f"({f['personnes']} personne{'s' if f['personnes'] > 1 else ''})",
                               total > plafond))
    elif reg.methode_ressources == reg.PARTS and montant(b.get("plafond_par_part")):
        parts = (montant(b.get("premiere_personne", 1)) + (montant(b.get("deuxieme_adulte")) if f["conjoint"] else 0)
                 + montant(b.get("par_personne", "0.5")) * (f["personnes"] - 1 - (1 if f["conjoint"] else 0)))
        quotient = (total / parts).quantize(Decimal(1)) if parts else Decimal(0)
        out.append(_repere("Quotient", f"{euros(quotient)} € par part ({_nombre(parts)} parts) pour un plafond de "
                                       f"{euros(b['plafond_par_part'])} €", quotient > montant(b["plafond_par_part"])))
    elif reg.methode_ressources == reg.UC and montant(b.get("plafond_par_uc")):
        uc = unites_consommation(reg, f)
        par_uc = (total / uc).quantize(Decimal(1)) if uc else Decimal(0)
        out.append(_repere("Ressources par UC", f"{euros(par_uc)} € par unité de consommation ({_nombre(uc)} UC) "
                                                f"pour un plafond de {euros(b['plafond_par_uc'])} €",
                           par_uc > montant(b["plafond_par_uc"])))
    if reg.ressources_exclues:
        out.append(_repere("Ressources exclues", reg.ressources_exclues))

    # Taux d'effort et reste à vivre
    loyer, charges, al, chauffage_inclus, _ = _loyers(demande)
    reste = loyer + (charges if reg.taux_effort_avec_charges else 0) - al
    if total and loyer:
        taux = (reste / total * 100).quantize(TROIS_DECIMALES)
        seuil = (reg.taux_effort_max_chauffage_inclus if chauffage_inclus and reg.taux_effort_max_chauffage_inclus
                 else reg.taux_effort_max)
        texte = f"{str(taux).replace('.', ',')} %" + (f" pour un maximum de {euros(seuil)} %" if seuil else "")
        out.append(_repere("Taux d'effort", texte, taux > seuil if seuil else None))
    if reg.reste_a_vivre_mode != reg.RAV_AUCUN and total:
        par_jour = (total - (loyer + charges - al)) / 30
        if reg.reste_a_vivre_mode == reg.RAV_UC:
            uc = unites_consommation(reg, f)
            valeur = (par_jour / uc) if uc else Decimal(0)
            mini = reg.reste_a_vivre_min
            texte = f"{euros(valeur)} € par jour et par UC"
        else:
            valeur = par_jour
            mini = ((reg.reste_a_vivre_min or 0) * f["adultes"] + (reg.reste_a_vivre_min_enfant or 0) * f["enfants"]
                    if reg.reste_a_vivre_min else None)
            texte = f"{euros(valeur)} € par jour pour le foyer"
        out.append(_repere("Reste à vivre", texte + (f" pour un minimum de {euros(mini)} €" if mini else ""),
                           valeur < mini if mini else None))

    # Plafonds et fréquence de chaque aide
    for ligne in lignes_aides(demande, jour):
        alertes = controler(ligne["regle"], ligne["montant"], ligne["historique"], jour)
        details = [f"{euros(ligne['montant'])} €" if ligne["montant"] else "rien de demandé"]
        if ligne["regle"].plafond is not None:
            details.append(f"maximum {euros(ligne['regle'].plafond)} €")
        dispo = reste_disponible(ligne["regle"], ligne["historique"], jour)
        if dispo is not None:
            details.append(f"reste {euros(dispo)} € sur {ligne['regle'].cumul_periode_mois} mois")
        details.append(ligne["forme"])
        # le dépassement du maximum se lit déjà dans « maximum … » : on n'ajoute que les autres raisons
        autres = [a.split(" : ", 1)[-1] for a in alertes if "demandés pour un maximum" not in a]
        out.append(_repere(ligne["regle"].libelle, " · ".join(details) + ("" if not autres else " — " + " ".join(autres)),
                           bool(alertes) if ligne["montant"] else None))
    return out


def _plafond(aide, demande, f):
    loyer, charges, _, _, typologie = _loyers(demande)
    if aide.plafond_mode == aide.MONTANT:
        return aide.plafond_montant
    if aide.plafond_mode == aide.MOIS_LOYER and aide.plafond_mois and loyer:
        return (aide.plafond_mois * (loyer if aide.loyer_hors_charges else loyer + charges)).quantize(Decimal("0.01"))
    if aide.plafond_mode == aide.PAR_PERSONNES:
        return _table(aide.plafond_table, f["personnes"])
    if aide.plafond_mode == aide.PAR_TYPOLOGIE:
        cle = (typologie or "").upper().replace(" ", "")
        table = {str(k).upper(): v for k, v in (aide.plafond_table or {}).items()}
        if cle in table:
            return montant(table[cle])
        # au-delà de la plus grande taille du tableau (« T5 et plus »)
        tailles = sorted((int(k[1:]), k) for k in table if k[1:].isdigit())
        if tailles and cle[1:].isdigit() and int(cle[1:]) > tailles[-1][0]:
            return montant(table[tailles[-1][1]])
    return None


def _forme(aide):
    if aide.forme == aide.MIXTE and aide.part_subvention_pct is not None:
        return f"{aide.part_subvention_pct} % subvention, {100 - aide.part_subvention_pct} % prêt"
    return aide.get_forme_display().lower()


def _historique(demande, aide):
    from logement.models import DemandeFSL
    passees = (DemandeFSL.objects.filter(beneficiaire=demande.beneficiaire, statut=DemandeFSL.ACCORDEE,
                                         type_aide=demande.type_aide).exclude(pk=demande.pk))
    out = []
    for p in passees:
        jour = p.date_decision or (timezone.localdate(p.date_modification) if p.date_modification else None)
        if demande.type_aide == "ACCES":
            m = (p.donnees or {}).get("proposition", {}).get(aide.code)
        else:
            m = (p.montant_accorde_pret or 0) + (p.montant_accorde_subvention or 0)
        if montant(m):
            out.append((jour, m))
    return out


def lignes_aides(demande, jour=None):
    """Une ligne par aide du catalogue concernée : règle (moteur commun), montant demandé, historique, forme."""
    reg = reglement(demande)
    catalogue = aides(reg, demande.type_aide)
    if not catalogue:
        return []
    f = foyer(demande.donnees or {}, jour)
    if demande.type_aide == "ACCES":
        prop = (demande.donnees or {}).get("proposition") or {}
        choisies = [(a, montant(prop.get(a.code))) for a in catalogue]
    else:
        demande_total = demande.total_propose or demande.montant_dette
        choisies = [(catalogue[0], montant(demande_total))]
    return [{"aide": a, "montant": m, "historique": _historique(demande, a), "forme": _forme(a),
             "regle": Regle(a.libelle, _plafond(a, demande, f), a.montant_min, a.delai_entre_mois, a.cumul_max,
                            a.cumul_periode_mois)} for a, m in choisies]


def alertes(demande, aujourd_hui=None):
    """Phrases d'alerte du règlement (s'ajoutent à fsl.alertes)."""
    return [f"{r['libelle']} : {r['texte']}" for r in reperes(demande, aujourd_hui) if r["etat"] == "alerte"]


def repartition(demande):
    """Prêt et subvention proposés d'après la forme de chaque aide du catalogue : (prêt, subvention) ou None."""
    lignes = lignes_aides(demande)
    if not lignes or not any(l["montant"] for l in lignes):
        return None
    pret = subvention = Decimal(0)
    for l in lignes:
        a, m = l["aide"], l["montant"]
        if a.forme == a.PRET:
            pret += m
        elif a.forme == a.MIXTE and a.part_subvention_pct is not None:
            s = (m * a.part_subvention_pct / 100).quantize(Decimal("0.01"))
            subvention += s
            pret += m - s
        else:
            subvention += m
    return pret, subvention
