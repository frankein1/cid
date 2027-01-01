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

# core/classeur.py
"""
Le classeur Excel du Département : toute son organisation dans un seul fichier, à quatre onglets.

    structures   MDS, CMS, antennes… : nom du type, rattachement à une autre structure, adresse, secteur
    services     directions et services, et leur rattachement
    missions     les missions de core/missions.py : libellé du Département, active ou non
    agents       le fichier des agents (core/agents_import.py) : structures, service, profils, 1 ou 0 par mission

- Le classeur est téléchargé prérempli avec ce que CID contient, puis déposé de nouveau.
- Un onglet absent ou vide ne change rien, une case vide non plus. Rien n'est supprimé par le classeur.
- L'aperçu enregistre pour de bon, puis annule : ce qui est montré est exactement ce qui sera fait, et un agent
  peut citer une structure créée dans le même fichier. À la moindre erreur, rien n'est enregistré.
- Le type d'une structure n'est qu'un nom. Qui voit quoi dépend du rattachement : une structure rattachée à une autre
  est vue par l'encadrement (CODIR) de celle-ci (MDS de proximité et de territoire, voir mds/models.py).
- CID ne peut pas créer une mission : il faut des écrans derrière. Le classeur renomme et désactive.
"""
import io

from django.core.exceptions import ValidationError
from django.db import transaction

from core import agents_import
from core.agents_import import CREATION, ERREUR, INCHANGE, MODIFICATION, NON, OUI, SEPARATEUR, _titre
from core.missions import MISSIONS
from core.parametres_import import ErreurImport

STRUCTURES, SERVICES, MISSIONS_, AGENTS = ONGLETS = ("structures", "services", "missions", "agents")
COLONNES = {
    STRUCTURES: ["code", "nom", "type", "rattachement", "adresse", "code_postal", "ville", "telephone", "courriel", "secteur"],
    SERVICES: ["code", "nom", "type", "rattachement", "courriel", "telephone"],
    MISSIONS_: ["mission", "libelle", "active"],
}
AIDE = {
    (STRUCTURES, "code"): "Obligatoire, 10 caractères au plus. Reconnaît la structure.",
    (STRUCTURES, "type"): "Le mot de votre Département : Centre médico-social, antenne, pôle… Libre.",
    (STRUCTURES, "rattachement"): "Code de la structure dont celle-ci dépend. L'encadrement de cette dernière verra ses dossiers. Vide : structure autonome.",
    (STRUCTURES, "secteur"): "Villes, arrondissements ou codes postaux couverts, séparés par |",
    (SERVICES, "code"): "Obligatoire, 20 caractères au plus. Reconnaît la direction ou le service.",
    (SERVICES, "type"): "direction ou service",
    (SERVICES, "rattachement"): "Code de la direction ou du service au-dessus.",
    (MISSIONS_, "mission"): "Nom de la colonne dans l'onglet agents. Ne pas modifier, ne pas ajouter de ligne.",
    (MISSIONS_, "libelle"): "Le nom de la mission dans votre Département.",
    (MISSIONS_, "active"): "1 : utilisée. 0 : désactivée, ses droits ne s'appliquent plus à personne.",
    (AGENTS, "matricule"): "Obligatoire. Reconnaît l'agent ; devient son identifiant si le compte est créé.",
    (AGENTS, "service"): "Code de la direction ou du service (onglet services).",
    (AGENTS, "profils"): "Codes de profils séparés par |",
}
MAX_LIGNES_ONGLET = 20000
FEMININS = {"maison", "antenne", "unite", "circonscription", "delegation", "agence", "mds", "mdsi", "utas", "utams",
            "permanence", "plateforme", "equipe", "direction", "residence", "cellule"}
D_ORIGINE = {"mds de territoire", "mds de proximite"}


# ------------------------------------------------------------------ téléchargement
def _donnees():
    from core.models import Profil, Service
    from mds.models import MDS
    structures = [[m.code_mds, m.nom, m.libelle_type, m.mds_territoire.code_mds if m.mds_territoire else "", m.adresse,
                   m.code_postal, m.ville, m.telephone, m.email, SEPARATEUR.join(str(c) for c in m.communes or [])]
                  for m in MDS.objects.filter(active=True).select_related("mds_territoire", "type_structure")]
    services = [[s.code, s.nom, "direction" if s.type_service == "DIRECTION" else "service",
                 s.service_parent.code if s.service_parent else "", s.contact_email, s.contact_telephone]
                for s in Service.objects.filter(actif=True).select_related("service_parent")]
    profils = {p.code: p for p in Profil.objects.all()}
    missions = [[colonne, profils[code].nom if code in profils else libelle,
                 "1" if code in profils and profils[code].actif else "0"] for colonne, code, libelle in MISSIONS]
    return {STRUCTURES: [COLONNES[STRUCTURES]] + structures, SERVICES: [COLONNES[SERVICES]] + services,
            MISSIONS_: [COLONNES[MISSIONS_]] + missions, AGENTS: agents_import.tableau()}


def exporter():
    """Le classeur prérempli, en octets (.xlsx)."""
    from openpyxl import Workbook
    from openpyxl.comments import Comment
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation
    classeur = Workbook()
    classeur.remove(classeur.active)
    for onglet, lignes in _donnees().items():
        feuille = classeur.create_sheet(onglet)
        for n, ligne in enumerate(lignes, start=1):
            for c, valeur in enumerate(ligne, start=1):
                cellule = feuille.cell(n, c)
                cellule.value = str(valeur or "") or None
                cellule.data_type = "s" if cellule.value else "n"      # jamais une formule
        colonnes = agents_import.COLONNES + list(agents_import.MISSION_CODE) if onglet == AGENTS else COLONNES[onglet]
        for c, colonne in enumerate(colonnes, start=1):
            titre, lettre = feuille.cell(1, c), get_column_letter(c)
            titre.font, titre.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="1F4E78")
            titre.alignment = Alignment(vertical="center")
            if (onglet, colonne) in AIDE:
                titre.comment = Comment(AIDE[onglet, colonne], "CID", width=320, height=110)
            largeur = max([len(str(ligne[c - 1] or "")) for ligne in lignes] + [8])
            feuille.column_dimensions[lettre].width = min(largeur, 45) + 3
            choix = ('"1,0"' if colonne == "active" or colonne in agents_import.MISSION_CODE
                     else '"direction,service"' if (onglet, colonne) == (SERVICES, "type") else None)
            if choix:
                liste = DataValidation(type="list", formula1=choix, allow_blank=True)
                feuille.add_data_validation(liste)
                liste.add(f"{lettre}2:{lettre}5000")
            for n in range(1, len(lignes) + 300):        # texte : garde les zéros du début (matricule, code postal)
                feuille.cell(n, c).number_format = "@"
        feuille.freeze_panes = "B2"
    sortie = io.BytesIO()
    classeur.save(sortie)
    return sortie.getvalue()


# ------------------------------------------------------------------ lecture
def _texte(valeur):
    if valeur is None:
        return ""
    if isinstance(valeur, bool):
        return "1" if valeur else "0"
    if isinstance(valeur, float) and valeur.is_integer():
        valeur = int(valeur)
    return str(valeur).strip()


def lire(octets):
    """Le classeur en {onglet: [[titres], [valeurs]…]} (textes). Lève ErreurImport s'il n'est pas lisible."""
    from openpyxl import load_workbook
    try:
        classeur = load_workbook(io.BytesIO(octets), read_only=True, data_only=True)
        feuilles = {_titre(f.title): f for f in classeur.worksheets}
        grilles = {}
        for onglet in ONGLETS:
            if onglet in feuilles:
                feuilles[onglet].reset_dimensions()
                grille = []
                for ligne in feuilles[onglet].iter_rows(values_only=True):
                    if len(grille) > MAX_LIGNES_ONGLET:
                        raise ErreurImport(f"Onglet {onglet} : trop de lignes ({MAX_LIGNES_ONGLET} au plus).")
                    grille.append([_texte(v) for v in ligne])
                while grille and not any(grille[-1]):
                    grille.pop()
                grilles[onglet] = grille
    except ErreurImport:
        raise
    except Exception:
        raise ErreurImport("Fichier illisible : déposez le classeur Excel (.xlsx) téléchargé depuis cette page.")
    inconnus = [f.title for titre, f in feuilles.items() if titre not in ONGLETS]
    if inconnus:
        raise ErreurImport(f"Onglet inconnu : {', '.join(inconnus)}. Onglets attendus : {', '.join(ONGLETS)}.")
    if not any(len(g) > 1 for g in grilles.values()):
        raise ErreurImport("Le classeur est vide.")
    return grilles


def _lignes(onglet, grille):
    """[(numéro, {colonne: valeur})] d'un onglet, sans les lignes vides."""
    if not grille:
        return []
    titres = [_titre(t).replace(" ", "_") for t in grille[0]]
    while titres and not titres[-1]:
        titres.pop()
    cle = COLONNES[onglet][0]
    inconnues = [t or "(sans titre)" for t in titres if t not in COLONNES[onglet]]
    if cle not in titres or inconnues or len(titres) != len(set(titres)):
        raise ErreurImport(f"Onglet {onglet} : colonnes attendues : {', '.join(COLONNES[onglet])}."
                           + (f" Colonne inconnue : {', '.join(inconnues)}." if inconnues else ""))
    lignes = [(n, {**dict.fromkeys(COLONNES[onglet], ""), **dict(zip(titres, brute))})
              for n, brute in enumerate(grille[1:], start=2)]
    return [(n, ligne) for n, ligne in lignes if any(ligne.values())]


# ------------------------------------------------------------------ structures, services, missions
class _Suivi:
    """Une ligne du compte rendu, telle qu'elle est montrée à l'administrateur."""

    def __init__(self, n, cle):
        self.n, self.cle, self.nom, self.nouveau = n, cle, "", False
        self.changements, self.erreurs = [], []

    def regler(self, objet, champ, valeur, titre):
        """Change un champ s'il diffère. Une valeur vide ne change rien."""
        if valeur in ("", None) or getattr(objet, champ) == valeur:
            return
        if not self.nouveau:
            self.changements.append(f"{titre} : {getattr(objet, champ) or '(vide)'} → {valeur}")
        setattr(objet, champ, valeur)

    def controler(self, objet, champs):
        """Contrôle les champs {champ: titre de colonne} avec les règles du modèle."""
        try:
            objet.clean_fields(exclude=[f.name for f in objet._meta.fields if f.name not in champs])
        except ValidationError as exc:
            self.erreurs += [f"{champs[c]} : {m}" for c, messages in exc.message_dict.items() for m in messages]

    def ligne(self):
        operation = (ERREUR if self.erreurs else CREATION if self.nouveau else
                     MODIFICATION if self.changements else INCHANGE)
        return {"n": self.n, "cle": self.cle, "nom": self.nom, "operation": operation,
                "changements": self.changements, "erreurs": self.erreurs}


def _tableau(onglet, lignes, existants, creer, remplir):
    """Première passe, commune aux structures et aux services : crée ou complète chaque objet, sans son rattachement.
    Renvoie (suivis, {code en majuscules: objet})."""
    suivis, vus = [], {}
    for n, ligne in lignes:
        suivi = _Suivi(n, ligne["code"])
        suivis.append((suivi, ligne))
        cle = ligne["code"].upper()
        if not cle:
            suivi.erreurs.append("code manquant")
            continue
        if cle in vus:
            suivi.erreurs.append(f"code déjà présent à la ligne {vus[cle]}")
            continue
        vus[cle] = n
        objet = existants.get(cle)
        suivi.nouveau = objet is None
        objet = objet or creer(ligne["code"])
        remplir(suivi, objet, ligne)
        suivi.nom = objet.nom
        if suivi.erreurs:
            continue
        if suivi.nouveau or suivi.changements:
            objet.save()
        existants[cle] = objet
    return suivis


def _rattacher(suivis, objets, champ):
    """Seconde passe : les rattachements, une fois tous les objets connus. Renvoie [(suivi, objet)] à contrôler."""
    changes = []
    for suivi, ligne in suivis:
        code = ligne["rattachement"]
        if suivi.erreurs or not code:
            continue
        objet, parent = objets[suivi.cle.upper()], objets.get(code.upper())
        if parent is None:
            suivi.erreurs.append(f"rattachement : code inconnu « {code} »")
        elif parent.pk == objet.pk:
            suivi.erreurs.append("rattachement : à elle-même")
        elif getattr(objet, f"{champ}_id") != parent.pk:
            suivi.changements.append(f"rattachement → {parent.nom}")
            setattr(objet, champ, parent)
            changes.append((suivi, objet))
    return changes


def _structures(lignes):
    from core.identite import identite
    from mds.models import MDS, TypeStructure
    types = {_titre(t.nom): t for t in TypeStructure.objects.all()}
    champs = {"code_mds": "code", "nom": "nom", "adresse": "adresse", "code_postal": "code_postal", "ville": "ville",
              "telephone": "telephone", "email": "courriel"}

    def remplir(suivi, mds, ligne):
        for champ, titre in champs.items():
            valeur = ligne[titre]
            if champ == "code_mds":
                continue
            if champ == "code_postal" and valeur.isdigit():
                valeur = valeur.zfill(5)                    # zéro du début effacé par le tableur
            if champ == "telephone" and valeur.isdigit() and len(valeur) == 9:
                valeur = "0" + valeur
            suivi.regler(mds, champ, valeur, titre)
        suivi.regler(mds, "communes", agents_import._valeurs(ligne["secteur"]), "secteur")
        suivi.controler(mds, champs)
        nom_type = ligne["type"]
        if _titre(nom_type) in D_ORIGINE and not mds.type_structure_id:
            return                                          # le nom d'origine de CID : il suit le rattachement
        if nom_type and _titre(nom_type) != _titre(mds.libelle_type) and not suivi.erreurs:
            type_ = types.get(_titre(nom_type))
            if type_ is None:
                type_ = TypeStructure(nom=nom_type, feminin=_titre(nom_type).split(" ")[0] in FEMININS)
                suivi.controler(type_, {"nom": "type"})
                if suivi.erreurs:
                    return
                type_.save()
                types[_titre(nom_type)] = type_
                suivi.changements.append(f"type créé : {nom_type}")
            else:
                suivi.changements.append(f"type : {type_.nom}")
            mds.type_structure = type_

    existants = {m.code_mds.upper(): m for m in MDS.objects.select_related("type_structure")}
    suivis = _tableau(STRUCTURES, lignes, existants,
                      lambda code: MDS(code_mds=code, departement=identite().nom[:100]), remplir)
    changes = _rattacher(suivis, existants, "mds_territoire")
    for suivi, mds in changes:
        if mds.mds_territoire.mds_territoire_id or any(o.pk == mds.mds_territoire_id for _, o in changes):
            suivi.erreurs.append("rattachement : cette structure dépend elle-même d'une autre (un seul niveau possible)")
        elif mds.mds_proximite.exclude(pk__in=[o.pk for _, o in changes]).exists():
            suivi.erreurs.append("rattachement : d'autres structures dépendent de celle-ci (un seul niveau possible)")
    for suivi, mds in changes:
        if not suivi.erreurs:
            mds.type_mds = MDS.PROXIMITE
            mds.save()                                       # recalcule les accès de l'encadrement (signaux de mds)
    for suivi, _ in suivis:
        mds = existants.get(suivi.cle.upper())
        if mds is not None and not mds.active and not suivi.erreurs:
            suivi.changements.append("structure fermée : elle le reste")
    return [suivi.ligne() for suivi, _ in suivis]


def _services(lignes):
    from core.models import Service
    champs = {"code": "code", "nom": "nom", "contact_email": "courriel", "contact_telephone": "telephone"}

    def remplir(suivi, service, ligne):
        for champ, titre in champs.items():
            if champ != "code":
                suivi.regler(service, champ, ligne[titre], titre)
        suivi.controler(service, champs)
        type_ = _titre(ligne["type"])
        if type_ not in ("", "direction", "service"):
            suivi.erreurs.append(f"type : mettre direction ou service, et non « {ligne['type']} »")
        elif type_ == "direction":
            suivi.regler(service, "type_service", "DIRECTION", "type")
        elif type_ == "service" and service.type_service == "DIRECTION":
            suivi.regler(service, "type_service", "CENTRAL", "type")

    existants = {s.code.upper(): s for s in Service.objects.all()}
    suivis = _tableau(SERVICES, lignes, existants, lambda code: Service(code=code), remplir)
    changes = _rattacher(suivis, existants, "service_parent")
    parents = {s.pk: s.service_parent_id for s in existants.values()}
    for suivi, service in changes:
        vus, pk = set(), service.pk
        while pk and pk not in vus:
            vus.add(pk)
            pk = parents.get(pk)
        if pk:
            suivi.erreurs.append("rattachement : les services tournent en rond")
        else:
            service.save()
    return [suivi.ligne() for suivi, _ in suivis]


def _missions(lignes):
    from core.models import Profil
    connues = {colonne: code for colonne, code, _ in MISSIONS}
    resultat, vus = [], set()
    for n, ligne in lignes:
        suivi = _Suivi(n, ligne["mission"])
        cle, active = _titre(ligne["mission"]), ligne["active"].lower()
        profil = Profil.objects.filter(code=connues.get(cle, "")).first()
        if cle not in connues:
            suivi.erreurs.append("mission inconnue de CID : elle demanderait un développement")
        elif cle in vus:
            suivi.erreurs.append("mission déjà présente plus haut")
        elif profil is None:
            suivi.erreurs.append("mission pas encore installée : relancez la mise à jour de CID (init_profils)")
        elif active and active not in OUI | NON:
            suivi.erreurs.append(f"active : mettre 1 ou 0, et non « {ligne['active']} »")
        else:
            suivi.regler(profil, "nom", ligne["libelle"], "libellé")
            if active and (active in OUI) != profil.actif:
                profil.actif = active in OUI
                suivi.changements.append("activée" if profil.actif else
                                         f"désactivée ({profil.utilisateurs.count()} agent(s) ne l'exercent plus)")
            suivi.controler(profil, {"nom": "libelle"})
            if suivi.changements and not suivi.erreurs:
                profil.save()
            suivi.nom = profil.nom
        vus.add(cle)
        resultat.append(suivi.ligne())
    return resultat


# ------------------------------------------------------------------ ensemble
def traiter(grilles, auteur, enregistrer=False, limite=agents_import.MAX_LIGNES):
    """Applique le classeur, puis annule tout s'il s'agit d'un aperçu ou s'il y a une erreur.
    Renvoie [{onglet, lignes, resume}]."""
    compte_rendu = []
    with transaction.atomic():
        for onglet, fonction in ((STRUCTURES, _structures), (SERVICES, _services), (MISSIONS_, _missions)):
            lignes = _lignes(onglet, grilles.get(onglet))
            if lignes:
                compte_rendu.append((onglet, fonction(lignes)))
        if len(grilles.get(AGENTS) or []) > 1:
            try:
                analyse = agents_import.analyser(grilles[AGENTS], auteur, limite)
            except ErreurImport as exc:
                raise ErreurImport(f"Onglet agents : {exc}")
            compte_rendu.append((AGENTS, [
                {**{k: l[k] for k in ("n", "operation", "changements", "erreurs")}, "cle": l["matricule"],
                 "nom": f"{l['agent'].last_name} {l['agent'].first_name}".strip()} for l in analyse]))
        fautif = any(l["erreurs"] for _, lignes in compte_rendu for l in lignes)
        if enregistrer and fautif:
            raise ErreurImport("Le classeur contient des erreurs : rien n'a été enregistré.")
        if enregistrer:
            if compte_rendu and compte_rendu[-1][0] == AGENTS:
                agents_import.enregistrer(analyse, auteur)
        else:
            transaction.set_rollback(True)
    return [{"onglet": onglet, "lignes": lignes, "resume": agents_import.resume(lignes)} for onglet, lignes in compte_rendu]
