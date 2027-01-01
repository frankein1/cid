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

# core/agents_import.py
"""
Import des agents par un fichier CSV (séparateur « ; »), pour ouvrir les comptes d'un Département :

    matricule;nom;prenom;courriel;mds;profils
    10234;EXEMPLE;Agathe;agathe.exemple@example.com;MDS01|MDS02;MDS_AGENTS_SOCIAUX
    10235;MODELE;Bruno;bruno.modele@example.com;;Service adoption

- Le matricule reconnaît l'agent : compte absent, il est créé (identifiant = matricule) ; présent, il est complété.
- mds : code(s) des MDS, séparés par « | » ; la première devient la MDS principale si l'agent n'en a pas.
- Le titre de la colonne « mds » suit le vocabulaire du Département (« cms », « eds »…) ; les deux sont acceptés.
- service : code de la direction ou du service de l'agent (un seul ; remplace le précédent).
- profils : code(s) ou nom(s) de profils, séparés par « | ».
- Une colonne par mission (core/missions.py : ip, aed, adultes_vulnerables…) : 1 si l'agent s'en occupe, 0 sinon.
  L'organisation change d'un Département à l'autre, et d'une MDS à l'autre : rien n'est déduit du métier.
- Une case vide ne change rien. Hors missions (0 la retire), l'import AJOUTE des MDS et des profils, il n'en retire jamais (fiche de l'agent).
- Un compte créé n'a pas de mot de passe : ProConnect, ou « Réinitialiser le mot de passe » le jour de la remise.
- À la moindre erreur, rien n'est enregistré. Chacun n'attribue que les profils auxquels il a droit
  (User.profils_attribuables) et ne modifie que les comptes qu'il peut gérer (User.peut_gerer_le_compte).
"""
import csv
import io
import unicodedata

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction

from core.missions import MISSIONS, PAR_DEFAUT
from core.parametres_import import ErreurImport, _decoder
from core.vocabulaire import vocab

COLONNES = ["matricule", "nom", "prenom", "courriel", "mds", "service", "profils"]
SEPARATEUR = "|"
MISSION_CODE = {colonne: code for colonne, code, _ in MISSIONS}
OUI, NON = {"1", "oui", "x"}, {"0", "non"}
MAX_LIGNES = 500          # au-delà, la page dépasserait le délai du serveur : plusieurs fichiers
FORMULE = ("=", "+", "-", "@")
CHAMPS = {"nom": "last_name", "prenom": "first_name", "courriel": "email"}
CREATION, MODIFICATION, INCHANGE, ERREUR = "creation", "modification", "inchange", "erreur"


# ------------------------------------------------------------------ titres des colonnes
def _titre(texte):
    """« Prénom » et « prenom » sont le même titre : minuscules, sans accent."""
    texte = unicodedata.normalize("NFKD", (texte or "").strip().lower())
    return " ".join("".join(c for c in texte if not unicodedata.combining(c)).split())


# Noms courants des structures de proximité : acceptés même si le vocabulaire n'est pas encore réglé
STRUCTURES = {"mds", "structure", "cms", "cdas", "eds", "mdsi", "utas"}


def titres():
    """Les titres du fichier, avec le mot du Département pour ses structures (Vocabulaire du Département)."""
    return [_titre(vocab().structure.mot) if c == "mds" else c for c in COLONNES] + list(MISSION_CODE)


def _colonne(titre):
    titre = _titre(titre)
    return "mds" if titre in STRUCTURES | {_titre(vocab().structure.mot)} else titre


# ------------------------------------------------------------------ fichiers à télécharger
def _cellule(texte):
    """Un tableur ne doit pas prendre un nom pour une formule : apostrophe devant, retirée à la lecture."""
    texte = str(texte or "")
    return "'" + texte if texte.startswith(FORMULE) else texte


def tableau():
    """Les agents actuels : titres puis lignes de texte (sans les super-administrateurs ni les comptes désactivés)."""
    agents = (get_user_model().objects.filter(is_active=True, is_superuser=False)
              .select_related("service_principal").prefetch_related("profils", "profils_mds__mds"))
    codes = {a.pk: {p.code for p in a.profils.all()} for a in agents}
    return [titres()] + [
        [a.matricule, a.last_name, a.first_name, a.email,
         SEPARATEUR.join(p.mds.code_mds for p in sorted(a.profils_mds.all(), key=lambda p: not p.principale)
                         if p.est_actif and not p.herite_de_id),
         a.service_principal.code if a.service_principal else "",
         SEPARATEUR.join(sorted(codes[a.pk] - set(MISSION_CODE.values()))),
         *("1" if code in codes[a.pk] else "0" for code in MISSION_CODE.values())] for a in agents]


def _csv(lignes):
    sortie = io.StringIO()
    w = csv.writer(sortie, delimiter=";", lineterminator="\n")
    w.writerows([_cellule(c) for c in ligne] for ligne in lignes)
    return "\ufeff" + sortie.getvalue()           # BOM : le fichier s'ouvre correctement dans Excel


def modele():
    """Fichier vide, avec les seuls titres de colonnes."""
    return _csv([titres()])


def exporter():
    """Les agents actuels, dans le format de l'import."""
    return _csv(tableau())


# ------------------------------------------------------------------ lecture et vérification
def _grille(contenu):
    """Le CSV en liste de lignes (listes de textes). Un classeur Excel donne directement cette liste."""
    if isinstance(contenu, list):
        return contenu
    try:
        return list(csv.reader(io.StringIO(_decoder(contenu).lstrip("\ufeff")), delimiter=";"))
    except csv.Error:
        raise ErreurImport("Fichier illisible : enregistrez-le en CSV UTF-8 (séparateur point-virgule).")


def _lignes(contenu):
    grille = _grille(contenu)
    colonnes = [_colonne(t) for t in grille[0]] if grille else []
    while colonnes and not colonnes[-1]:                # colonnes vides ajoutées à droite par le tableur
        colonnes.pop()
    inconnues = [t for t in colonnes if t not in COLONNES and t not in MISSION_CODE]
    if not {"matricule", "nom", "prenom"} <= set(colonnes) or inconnues or len(colonnes) != len(set(colonnes)):
        raise ErreurImport(f"Colonnes attendues : {';'.join(titres())} (séparateur point-virgule)."
                           + (f" Colonne inconnue : {', '.join(t or '(sans titre)' for t in inconnues)}." if inconnues else ""))
    resultat = []
    for n, brute in enumerate(grille[1:], start=2):
        if any(v.strip() for v in brute[len(colonnes):]):
            raise ErreurImport(f"Ligne {n} : trop de colonnes. Séparez plusieurs {vocab().structure} ou profils "
                               f"par « {SEPARATEUR} ».")
        ligne = dict.fromkeys([*COLONNES, *MISSION_CODE], "")
        for colonne, valeur in zip(colonnes, brute):
            valeur = valeur.strip()
            ligne[colonne] = valeur[1:] if valeur[:1] == "'" and valeur[1:].startswith(FORMULE) else valeur
        if any(ligne.values()):
            resultat.append((n, ligne))
    if not resultat:
        raise ErreurImport("Le fichier ne contient aucun agent.")
    return resultat


def _valeurs(texte):
    """Les éléments d'une case « a|b », sans doublon, dans l'ordre."""
    return list(dict.fromkeys(v.strip() for v in texte.split(SEPARATEUR) if v.strip()))


def analyser(contenu, auteur, limite=MAX_LIGNES):
    """Vérifie tout le fichier sans rien enregistrer. Renvoie une liste de lignes :
    {n, matricule, agent, operation, changements, erreurs, …}. Lève ErreurImport si le fichier est illisible."""
    from core.models import Profil, Service
    from mds.models import MDS
    User = get_user_model()

    lignes = _lignes(contenu)
    comptes, sans_zeros, identifiants, courriels = {}, {}, {}, {}
    for u in User.objects.select_related("service_principal").prefetch_related("profils", "profils_mds__mds"):
        comptes[u.matricule.upper()] = u
        sans_zeros[u.matricule.upper().lstrip("0")] = u
        identifiants[u.username.upper()] = u.pk
        if u.email:
            courriels.setdefault(u.email.lower(), set()).add(u.pk)
    services = {s.code.upper(): s for s in Service.objects.filter(actif=True)}
    liste_mds = {m.code_mds.upper(): m for m in MDS.objects.filter(active=True)}
    profils = {}
    for p in Profil.objects.filter(actif=True):
        profils[p.nom.casefold()] = p
    for p in Profil.objects.filter(actif=True):       # en cas d'homonymie, le code l'emporte
        profils[p.code.casefold()] = p
    attribuables = set(auteur.profils_attribuables().values_list("pk", flat=True))

    resultat, vus, courriels_du_fichier = [], {}, {}
    for n, ligne in lignes:
        erreurs, changements = [], []
        matricule = ligne["matricule"]
        cle = matricule.upper()
        compte = comptes.get(cle)
        if not matricule:
            erreurs.append("matricule manquant")
        elif cle in vus:
            erreurs.append(f"matricule déjà présent à la ligne {vus[cle]}")
        elif compte is None and cle.lstrip("0") in sans_zeros:
            erreurs.append(f"matricule proche d'un compte existant ({sans_zeros[cle.lstrip('0')].matricule}) : "
                           "les zéros du début ont sans doute été effacés par le tableur")
        elif compte is None and cle in identifiants:
            erreurs.append("un autre compte a déjà ce matricule pour identifiant")
        vus.setdefault(cle, n)

        if compte is None:
            operation = CREATION
            agent = User(username=matricule, matricule=matricule)
            for colonne in ("nom", "prenom"):
                if not ligne[colonne]:
                    erreurs.append(f"{colonne} manquant")
        else:
            operation = MODIFICATION
            agent = compte
            if compte.is_superuser or not auteur.peut_gerer_le_compte(compte):
                erreurs.append("vous ne pouvez pas modifier ce compte (le vôtre, ou un compte de niveau supérieur)")

        # identité et courriel
        modifies = []
        for colonne, champ in CHAMPS.items():
            valeur = ligne[colonne].lower() if champ == "email" else ligne[colonne]
            if valeur and valeur != getattr(agent, champ):
                if compte is not None:
                    changements.append(f"{colonne} : {getattr(agent, champ) or '(vide)'} → {valeur}")
                if champ == "email" and (not agent.email_professionnel or agent.email_professionnel == agent.email):
                    agent.email_professionnel = valeur
                    modifies.append("email_professionnel")
                setattr(agent, champ, valeur)
                modifies.append(champ)
        try:
            controles = {"last_name", "first_name", "email"} | ({"username", "matricule"} if compte is None else set())
            agent.clean_fields(exclude=[f.name for f in User._meta.fields if f.name not in controles])
        except ValidationError as exc:
            if matricule:
                erreurs += [m for messages in exc.message_dict.values() for m in messages]
        if "email" in modifies:        # ProConnect retrouve l'agent par son courriel : il doit être unique
            if courriels.get(agent.email, set()) - {agent.pk}:
                erreurs.append(f"le courriel {agent.email} est déjà celui d'un autre compte")
            elif agent.email in courriels_du_fichier:
                erreurs.append(f"courriel déjà présent à la ligne {courriels_du_fichier[agent.email]}")
        if agent.email:
            courriels_du_fichier.setdefault(agent.email, n)

        # direction ou service
        if ligne["service"]:
            service = services.get(ligne["service"].upper())
            if service is None:
                erreurs.append(f"direction ou service inconnu « {ligne['service']} »")
            elif service.pk != agent.service_principal_id:
                ancien = agent.service_principal
                changements.append(f"service : {ancien.code} → {service.code}" if ancien else f"+ service {service.nom}")
                agent.service_principal = service
                modifies.append("service_principal")

        # profils
        actuels = {p.pk for p in agent.profils.all()} if compte else set()
        nouveaux_profils = []
        for texte in _valeurs(ligne["profils"]):
            profil = profils.get(texte.casefold())
            if profil is None:
                erreurs.append(f"profil inconnu « {texte} »")
            elif profil.pk in actuels or profil in nouveaux_profils:
                continue
            elif profil.pk not in attribuables:
                erreurs.append(f"vous ne pouvez pas attribuer le profil « {profil.nom} »")
            else:
                nouveaux_profils.append(profil)
                changements.append(f"+ profil {profil.nom}")

        # missions : 1 la donne, 0 la retire, vide ne change rien
        profils_retires, refusees = [], []
        d_office = {code for p in nouveaux_profils for code in PAR_DEFAUT.get(p.code, ())}
        for colonne, code, libelle in MISSIONS:
            valeur = ligne[colonne].lower()
            profil = profils.get(code.casefold())
            if not valeur or (valeur in NON and profil is None):      # mission désactivée par le Département
                if not valeur and code in d_office and profil and profil.pk not in actuels and profil not in nouveaux_profils:
                    changements.append(f"+ mission : {libelle} (donnée d'office avec ce profil ; 0 pour l'éviter)")
                continue
            if valeur not in OUI | NON:
                erreurs.append(f"{colonne} : mettre 1 ou 0, et non « {ligne[colonne]} »")
            elif profil is None:
                erreurs.append(f"{colonne} : mission désactivée ou absente (profil {code})")
            elif valeur in NON and profil in nouveaux_profils:
                erreurs.append(f"{colonne} : 0, alors que la colonne profils donne cette mission")
            elif valeur in NON and profil.pk not in actuels:
                refusees.append(profil)        # un profil ajouté peut la donner par défaut (cadre de MDS)
            elif (valeur in OUI) == (profil.pk in actuels or profil in nouveaux_profils):
                continue
            elif profil.pk not in attribuables:
                erreurs.append(f"vous ne pouvez pas changer la mission « {libelle} »")
            elif valeur in OUI:
                nouveaux_profils.append(profil)
                changements.append(f"+ mission : {libelle}")
            else:
                profils_retires.append(profil)
                changements.append(f"− mission retirée : {libelle}")

        # MDS
        rattachements = {p.mds_id: p for p in agent.profils_mds.all()} if compte else {}
        nouvelles_mds = []
        for texte in _valeurs(ligne["mds"]):
            mds = liste_mds.get(texte.upper())
            if mds is None:
                erreurs.append(f"{vocab().structure} : code inconnu ou structure fermée « {texte} »")
                continue
            deja = rattachements.get(mds.pk)
            if mds in nouvelles_mds or (deja and deja.est_actif and not deja.herite_de_id):
                continue
            nouvelles_mds.append(mds)
            retour = deja and not deja.herite_de_id
            changements.append(f"+ {mds.code_mds}" + (" (de nouveau rattaché)" if retour else ""))

        if compte is not None and not compte.is_active and not erreurs:
            changements.append("compte désactivé : il le reste")
        if erreurs:
            operation = ERREUR
        elif compte is not None and not (modifies or nouveaux_profils or profils_retires or nouvelles_mds):
            operation = INCHANGE
        resultat.append({
            "n": n, "matricule": matricule, "agent": agent, "operation": operation, "changements": changements,
            "erreurs": erreurs, "modifies": modifies, "profils": nouveaux_profils, "retires": profils_retires + refusees, "mds": nouvelles_mds})
    # Seuls comptent les agents à écrire : la liste complète d'un grand Département peut être redéposée
    a_ecrire = sum(ligne["operation"] in (CREATION, MODIFICATION) for ligne in resultat)
    if limite and a_ecrire > limite:
        raise ErreurImport(f"{a_ecrire} agents à créer ou à compléter : {limite} au plus en une fois. "
                           "Découpez le fichier en plusieurs.")
    return resultat


def resume(lignes):
    return {op: sum(1 for ligne in lignes if ligne["operation"] == op)
            for op in (CREATION, MODIFICATION, INCHANGE, ERREUR)}


# ------------------------------------------------------------------ enregistrement
def _rattacher(agent, mds_ajoutees, recalculer):
    from mds.models import UserMDSProfile
    siens = UserMDSProfile.objects.filter(user=agent, herite_de__isnull=True, actif=True)
    a_une_principale = any(p.principale and p.est_actif for p in siens)
    if recalculer:
        for p in siens:
            p.user = agent
            p.save()                     # un agent devenu cadre gère les comptes de sa MDS (signal de mds/models.py)
    for mds in mds_ajoutees:
        p = UserMDSProfile.objects.filter(user=agent, mds=mds).first() or UserMDSProfile(user=agent, mds=mds)
        p.user = agent
        # Un retour, ou un accès hérité du CODIR qui devient propre : on repart sans les anciens droits locaux
        p.actif, p.date_fin, p.herite_de = True, None, None
        p.fonction = p.role_specifique = ""
        p.peut_gerer_utilisateurs = p.peut_voir_statistiques = p.equipe_ip = False
        p.principale, a_une_principale = not a_une_principale, True
        p.save()


def enregistrer(lignes, auteur):
    """Enregistre des lignes analysées sans erreur (dans la transaction de l'appelant)."""
    for ligne in lignes:
        agent = ligne["agent"]
        if ligne["operation"] == CREATION:
            agent.cree_par = auteur
            agent.force_change_password = True
            agent.set_unusable_password()
            agent.save()
        elif ligne["operation"] == MODIFICATION:
            if ligne["modifies"]:
                agent.modifie_par = auteur
                agent.save(update_fields=[*ligne["modifies"], "modifie_par"])
        else:
            continue
        if ligne["profils"]:
            agent.profils.add(*ligne["profils"])
        if ligne["retires"]:               # après les ajouts, qui peuvent donner des missions par défaut
            agent.profils.remove(*ligne["retires"])
        _rattacher(agent, ligne["mds"], recalculer=bool(ligne["profils"]))


def importer(contenu, auteur, limite=MAX_LIGNES):
    """Importe le fichier (tout ou rien) et renvoie le résumé. Le fichier est vérifié de nouveau, avec les droits
    et les comptes du moment."""
    with transaction.atomic():
        lignes = analyser(contenu, auteur, limite)
        bilan = resume(lignes)
        if bilan[ERREUR]:
            raise ErreurImport(f"{bilan[ERREUR]} ligne(s) en erreur : rien n'a été enregistré.")
        enregistrer(lignes, auteur)
    return bilan
