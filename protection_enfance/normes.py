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

# protection_enfance/normes.py
"""
Règles légales de la protection de l'enfance : le « noyau » de CID.

  - Une règle légale se lit partout et ne se modifie nulle part à l'écran : elle change avec une version de CID,
    relue et testée. Le Département règle le reste (ParametresEnfance), sans pouvoir dépasser la loi.
  - Chaque règle porte son article, la fonction de CID qui l'applique et l'historique de ses valeurs.
  - `verifie=False` : l'article n'a pas été relu sur le texte officiel. L'écran l'affiche « à valider ».

Mettre à jour après un changement de loi (voir docs/ENFANCE_REGLES.md) : ajouter une Version à la règle, sans jamais
effacer l'ancienne (les mesures décidées avant continuent de la suivre), puis changer VERSION_NOYAU.
"""
from dataclasses import dataclass
from datetime import date

VERSION_NOYAU = "2026-12-29"

# Loi « protection des enfants » votée le 17/12/2026. None = pas encore promulguée : ses règles s'affichent, elles ne
# s'appliquent pas. À remplacer par la date d'entrée en vigueur, une fois le texte publié au Journal officiel relu.
DATE_LOI_2026: date | None = None
NOM_LOI_2026 = "Loi relative à la protection des enfants, votée le 17/12/2026"
SOURCE_LOI_2026 = "https://www.senat.fr/leg/pjl26-234.html"
SOURCE_CE_JM = "https://www.conseil-etat.fr/fr/arianeweb/CE/decision/2024-03-12/492184"
SOURCE_CNIL = "https://www.cnil.fr/sites/default/files/atoms/files/referentiel_protection_enfance.pdf"

ACTUEL, LOI_2026 = 'ACTUEL', 'LOI_2026'


@dataclass(frozen=True)
class Version:
    """Une valeur de la règle et le texte qui la fixe. `valeur` None : règle sans chiffre."""
    article: str
    regle: str
    valeur: int | None = None
    texte: str = ACTUEL            # ACTUEL ou LOI_2026
    verifie: bool = False
    source: str = ""

    @property
    def date_effet(self):
        return DATE_LOI_2026 if self.texte == LOI_2026 else None

    def en_vigueur(self, jour):
        if self.texte == ACTUEL:
            return True
        return bool(DATE_LOI_2026 and jour and jour >= DATE_LOI_2026)

    @property
    def etat(self):
        if self.texte == LOI_2026 and DATE_LOI_2026 is None:
            return "Votée, pas encore applicable"
        return "Vérifiée" if self.verifie else "Article à valider"


@dataclass(frozen=True)
class Regle:
    code: str
    domaine: str
    libelle: str
    fonction: str                  # où CID l'applique
    versions: tuple                # de la plus ancienne à la plus récente
    unite: str = ""
    couverte: bool = True          # False : fonction prévue, pas encore dans CID


def _loi(article, regle, valeur=None):
    return Version(article, regle, valeur, LOI_2026, True, SOURCE_LOI_2026)


MESURES, SUIVI, ACCUEIL, JEUNES = "Durée des mesures", "Suivi de l'enfant", "Accueil", "Jeunes majeurs"
IP, DONNEES = "Informations préoccupantes", "Données personnelles"
AGREMENT, PUPILLES = "Assistants familiaux", "Adoption et pupilles de l'État"

REGLES = (
    # ------------------------------------------------------------------ informations préoccupantes
    Regle('IP_EVALUATION', IP, "Évaluation d'une information préoccupante", "Échéance de l'IP", (
        Version("CASF, D. 226-2-4", "Évaluation terminée dans les trois mois suivant la réception.", 3),), "mois"),
    # ------------------------------------------------------------------ durées
    Regle('DUREE_ADMINISTRATIVE', MESURES, "Mesure administrative : durée maximale",
          "Fin prévue et alerte de dépassement", (
              Version("CASF, L. 223-5", "Un an au plus, renouvelable (TISF, AED, accueil provisoire, jeune majeur).", 12),),
          "mois"),
    Regle('DUREE_JUDICIAIRE', MESURES, "Mesure judiciaire : durée maximale", "Fin prévue et alerte de dépassement", (
        Version("Code civil, 375", "Deux ans au plus, renouvelable. Exception : accueil de longue durée décidé par le juge.",
                24, verifie=True, source="https://www.assemblee-nationale.fr/dyn/17/textes/l17b2841_etude-impact"),),
          "mois"),
    Regle('DUREE_PLACEMENT_JEUNE', MESURES, "Placement d'un jeune enfant : durée maximale",
          "Fin prévue et alerte de dépassement", (
              _loi("Code civil, 375", "Enfant confié à l'ASE avant ses trois ans (âge au jour du prononcé) : un an. "
                   "Renouvellement plus long possible pour la continuité du lieu de vie.", 12),), "mois"),
    Regle('AGE_PLACEMENT_JEUNE', MESURES, "Placement d'un jeune enfant : âge", "Calcul de la durée maximale", (
        _loi("Code civil, 375", "Moins de trois ans au jour du prononcé.", 3),), "ans"),
    Regle('RENOUVELLEMENT_MOTIVE', MESURES, "Renouvellement d'un placement : motif", "Motif demandé au renouvellement", (
        _loi("Code civil, 375", "Décision spécialement motivée du juge des enfants."),)),
    Regle('AEMO_RENFORCEE_SERVICE', MESURES, "AEMO renforcée à l'initiative du service : durée",
          "Prévu : dates du renforcement", (
              _loi("Code civil, 375-2", "Six mois au plus ; renouvelée par décision motivée. Le juge et les parents sont "
                   "informés sans délai.", 6),), "mois", couverte=False),
    # ------------------------------------------------------------------ suivi
    Regle('ACCORD_ECRIT', SUIVI, "Accord pour une mesure administrative", "Champ « Accord » et point d'attention", (
        Version("CASF, L. 223-2", "Accord écrit des titulaires de l'autorité parentale."),
        _loi("CASF, L. 222-2 et L. 223-2", "L'accord d'un seul titulaire suffit, sauf opposition de l'autre (délai et "
             "conditions fixés par décret). Une intervention au domicile demande l'accord des titulaires qui y vivent."))),
    Regle('PPE', SUIVI, "Projet pour l'enfant", "Échéance de la mesure", (
        Version("CASF, L. 223-1-1 et D. 223-12", "Établi dans les trois mois du début de la mesure.", 3),), "mois"),
    Regle('PPE_CONTENU', SUIVI, "Projet pour l'enfant : contenu et destinataires", "Prévu : rédaction dans CID", (
        Version("CASF, L. 223-1-1 et D. 223-13 à D. 223-17", "Domaines de vie, interventions, rôle des parents et des tiers, "
                "référent, personne de confiance, bilan de santé."),
        _loi("CASF, L. 223-1-1", "Prend aussi en compte les risques d'exploitation sexuelle.")), couverte=False),
    Regle('RAPPORT', SUIVI, "Rapport de situation", "Échéance de la mesure", (
        Version("Code civil, 375 ; CASF, L. 223-5", "Tous les ans.", 12, verifie=True, source=SOURCE_LOI_2026),), "mois"),
    Regle('RAPPORT_JEUNE', SUIVI, "Rapport de situation d'un jeune enfant", "Échéance de la mesure", (
        Version("Code civil, 375 ; CASF, L. 223-5", "Tous les six mois.", 6, verifie=True, source=SOURCE_LOI_2026),), "mois"),
    Regle('AGE_RAPPORT_JEUNE', SUIVI, "Rapport tous les six mois : âge", "Échéance de la mesure", (
        Version("Code civil, 375", "Moins de deux ans.", 2, verifie=True, source=SOURCE_LOI_2026),
        _loi("Code civil, 375", "Moins de trois ans.", 3)), "ans"),
    # ------------------------------------------------------------------ accueil
    Regle('ENTOURAGE_URGENCE', ACCUEIL, "Accueil en urgence : évaluation de l'entourage", "Échéance de la mesure", (
        _loi("Code civil, 375-3", "Dans les trois mois de la décision ; rapport transmis au juge.", 3),), "mois"),
    Regle('AVIS_DEPARTEMENT', ACCUEIL, "Accueil hors du département : avis à l'autre Département",
          "Point d'attention sur le lieu d'accueil", (
              _loi("CASF, L. 221-2", "Un mois avant l'arrivée ; en urgence, sans délai.", 1),), "mois"),
    # ------------------------------------------------------------------ jeunes majeurs
    Regle('AGE_FIN_JEUNE_MAJEUR', JEUNES, "Prise en charge : âge limite", "Refus à la saisie et point d'attention", (
        Version("CASF, L. 222-5", "Majeurs de moins de vingt et un ans et mineurs émancipés.", 21, verifie=True,
                source=SOURCE_CE_JM),), "ans"),
    Regle('JM_DROIT', JEUNES, "Droit des jeunes confiés à l'ASE avant leur majorité", "Prévu : instruction de la demande", (
        Version("CASF, L. 222-5, 5°", "Prise en charge s'ils n'ont ni ressources ni soutien familial suffisants, sauf "
                "obligation de quitter le territoire. Les autres jeunes peuvent aussi être aidés.", verifie=True,
                source=SOURCE_CE_JM),), couverte=False),
    Regle('JM_ENTRETIENS', JEUNES, "Entretiens avant la majorité et après la sortie", "Prévu : échéances", (
        Version("CASF, L. 222-5-1 et L. 222-5-2-1", "Un an avant la majorité au plus tard, puis six mois après la sortie."),),
          couverte=False),
    # ------------------------------------------------------------------ agrément, adoption
    Regle('AF_AGREMENT', AGREMENT, "Agrément des assistants familiaux", "Prévu : module agrément", (
        Version("CASF, L. 421-3 à L. 421-6", "Cinq ans, trois jeunes accueillis au plus sauf dérogation, décision sous "
                "quatre mois."),
        _loi("CASF, L. 421-3 et L. 421-3-1", "Contrôle au moins tous les trois ans ; agrément limité aux accueils relais "
             "(modalités fixées par décret).")), couverte=False),
    Regle('ADOPTION_AGREMENT', PUPILLES, "Agrément en vue d'adoption", "Prévu : module adoption", (
        Version("CASF, L. 225-2", "Décision sous neuf mois, sur avis conforme de la commission ; valable cinq ans ; écart "
                "d'âge de cinquante ans au plus, sauf justes motifs."),
        _loi("CASF, L. 225-2", "Contrôle d'honorabilité du candidat et des plus de treize ans vivant à son domicile.")),
          couverte=False),
    Regle('PUPILLES_ADMISSION', PUPILLES, "Admission comme pupille de l'État", "Prévu : module adoption", (
        Version("CASF, L. 224-4 à L. 224-8", "Six cas d'admission ; délais de deux ou six mois ; recours de trente jours."),),
          couverte=False),
    Regle('DELAISSEMENT', PUPILLES, "Délaissement parental", "Prévu : module adoption", (
        Version("Code civil, 381-1 et 381-2", "Absence de relations pendant un an.", 12, verifie=True, source=SOURCE_LOI_2026),
        _loi("Code civil, 381-1", "Peut être abaissé à huit mois si l'enfant a moins de trois ans.", 8)), "mois",
          couverte=False),
    # ------------------------------------------------------------------ données
    Regle('ACCES_TRACE', DONNEES, "Accès limités et journal d'activité", "Droits du module, journal d'activité", (
        Version("RGPD, 32 ; référentiel CNIL protection de l'enfance", "Profils d'habilitation et journalisation "
                "(référentiel recommandé, non obligatoire).", verifie=True, source=SOURCE_CNIL),)),
    Regle('REGISTRE_AIPD', DONNEES, "Registre des traitements et analyse d'impact", "À tenir par le Département", (
        Version("RGPD, 30 et 35", "Traitement inscrit au registre ; analyse d'impact avant la mise en service.", verifie=True,
                source=SOURCE_CNIL),), couverte=False),
)
PAR_CODE = {r.code: r for r in REGLES}


def version_applicable(code, jour):
    """Dernière version en vigueur ce jour-là ; None si la règle n'existe pas encore."""
    return next((v for v in reversed(PAR_CODE[code].versions) if v.en_vigueur(jour)), None)


def valeur(code, jour):
    v = version_applicable(code, jour)
    return v.valeur if v else None


def loi_2026(jour):
    return bool(DATE_LOI_2026 and jour and jour >= DATE_LOI_2026)
