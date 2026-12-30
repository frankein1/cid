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

VERSION_NOYAU = "2026-12-30"

# Loi « protection des enfants » votée le 17/12/2026. None = pas encore promulguée : ses règles s'affichent, elles ne
# s'appliquent pas. À remplacer par la date d'entrée en vigueur, une fois le texte publié au Journal officiel relu.
DATE_LOI_2026: date | None = None
NOM_LOI_2026 = "Loi relative à la protection des enfants, votée le 17/12/2026"
SOURCE_LOI_2026 = "https://www.senat.fr/leg/pjl26-234.html"
LEGIFRANCE = "https://www.legifrance.gouv.fr/codes/article_lc/"      # + identifiant de la version lue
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
AGREMENT, ADOPTION, PUPILLES = "Assistants familiaux", "Agrément pour l'adoption", "Pupilles de l'État"

REGLES = (
    # ------------------------------------------------------------------ informations préoccupantes
    Regle('IP_EVALUATION', IP, "Évaluation d'une information préoccupante", "Échéance de l'IP", (
        Version("CASF, D. 226-2-4",
                "Trois mois à compter de la réception ; délai réduit selon le danger et l'âge, "
                "notamment avant deux ans.", 3,
                verifie=True, source=LEGIFRANCE + "LEGIARTI000033336311"),), "mois"),
    # ------------------------------------------------------------------ durées
    Regle('DUREE_ADMINISTRATIVE', MESURES, "Mesure administrative : durée maximale",
          "Fin prévue et alerte de dépassement", (
              Version("CASF, L. 223-5",
                "Un an au plus, renouvelable (TISF, AED, accueil provisoire, jeune majeur).", 12,
                verifie=True, source=LEGIFRANCE + "LEGIARTI000045205199"),),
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
        Version("CASF, L. 223-2 et L. 222-2",
                "Admission à l'ASE : accord écrit des représentants légaux, ou du mineur "
                "émancipé. Aide à domicile (TISF, AED) : accord de la mère, du père ou de la "
                "personne qui a la charge de l'enfant.",
                verifie=True, source=LEGIFRANCE + "LEGIARTI000006796811"),
        _loi("CASF, L. 222-2 et L. 223-2", "L'accord d'un seul titulaire suffit, sauf opposition de l'autre (délai et "
             "conditions fixés par décret). Une intervention au domicile demande l'accord des titulaires qui y vivent."))),
    Regle('PPE', SUIVI, "Projet pour l'enfant", "Échéance de la mesure", (
        Version("CASF, L. 223-1-1 et D. 223-12",
                "Établi dans les trois mois du début de la mesure.", 3,
                verifie=True, source=LEGIFRANCE + "LEGIARTI000033167650"),), "mois"),
    Regle('PPE_CONTENU', SUIVI, "Projet pour l'enfant : contenu et destinataires", "Prévu : rédaction dans CID", (
        Version("CASF, L. 223-1-1 et D. 223-13 à D. 223-17",
                "Domaines de vie, interventions, rôle des parents et des tiers, référent, "
                "personne de confiance, bilan de santé, annexe sur les actes usuels.",
                verifie=True, source=LEGIFRANCE + "LEGIARTI000045136789"),
        _loi("CASF, L. 223-1-1", "Prend aussi en compte les risques d'exploitation sexuelle.")), couverte=False),
    Regle('RAPPORT', SUIVI, "Rapport de situation", "Échéance de la mesure", (
        Version("CASF, L. 223-5 ; Code civil, 375",
                "Au moins une fois par an.", 12,
                verifie=True, source=LEGIFRANCE + "LEGIARTI000045205199"),), "mois"),
    Regle('RAPPORT_JEUNE', SUIVI, "Rapport de situation d'un jeune enfant", "Échéance de la mesure", (
        Version("CASF, L. 223-5 ; Code civil, 375",
                "Tous les six mois.", 6,
                verifie=True, source=LEGIFRANCE + "LEGIARTI000045205199"),), "mois"),
    Regle('AGE_RAPPORT_JEUNE', SUIVI, "Rapport tous les six mois : âge", "Échéance de la mesure", (
        Version("CASF, L. 223-5",
                "Moins de trois ans depuis la loi du 21 février 2022. L'article 375 du Code "
                "civil en est resté à deux ans : CID suit la règle la plus protectrice.", 3,
                verifie=True, source=LEGIFRANCE + "LEGIARTI000045205199"),
        _loi("Code civil, 375", "Moins de trois ans : le Code civil s'aligne.", 3)), "ans"),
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
    Regle('JM_DROIT', JEUNES, "Droit des jeunes confiés à l'ASE avant leur majorité", "Analyse de la demande", (
        Version("CASF, L. 222-5, 5°", "Prise en charge s'ils n'ont ni ressources ni soutien familial suffisants, sauf "
                "obligation de quitter le territoire. Les autres jeunes peuvent aussi être aidés.", verifie=True,
                source=SOURCE_CE_JM),)),
    Regle('JM_BESOINS', JEUNES, "Besoins couverts par l'accompagnement", "Demande de jeune majeur", (
        Version("CASF, R. 222-6",
                "Ressources, logement, emploi ou formation, soins, démarches, accompagnement "
                "socio-éducatif.",
                verifie=True, source=LEGIFRANCE + "LEGIARTI000046153495"),)),
    Regle('JM_ENTRETIEN_AVANT', JEUNES, "Entretien avant la majorité", "Échéance de la mesure d'accueil", (
        Version("CASF, L. 222-5-1",
                "Au plus tard un an avant la majorité ; dans les meilleurs délais si l'enfant "
                "est accueilli après dix-sept ans.", 17,
                verifie=True, source=LEGIFRANCE + "LEGIARTI000045136761"),), "ans"),
    Regle('JM_ENTRETIEN_SORTIE', JEUNES, "Entretien après la sortie", "Liste des jeunes sortis", (
        Version("CASF, L. 222-5-2-1",
                "Six mois après la sortie, pour les majeurs et les mineurs émancipés.", 6,
                verifie=True, source=LEGIFRANCE + "LEGIARTI000045135080"),), "mois"),
    # ------------------------------------------------------------------ assistants familiaux
    Regle('AF_DECISION', AGREMENT, "Décision d'agrément : délai", "Échéance du dossier", (
        Version("CASF, L. 421-6 et D. 421-11",
                "Quatre mois à partir du dossier complet ; sans réponse, l'agrément est acquis.", 4,
                verifie=True, source=LEGIFRANCE + "LEGIARTI000045137153"),), "mois"),
    Regle('AF_PROLONGATION', AGREMENT, "Décision d'agrément : prolongation", "Échéance du dossier", (
        Version("CASF, L. 421-6",
                "Deux mois de plus, par décision motivée.", 2,
                verifie=True, source=LEGIFRANCE + "LEGIARTI000045137153"),), "mois"),
    Regle('AF_DUREE', AGREMENT, "Durée de l'agrément", "Fin de l'agrément", (
        Version("CASF, D. 421-13 et D. 421-22",
                "Cinq ans. Sans limitation de durée seulement au renouvellement, avec le "
                "diplôme d'État.", 60,
                verifie=True, source=LEGIFRANCE + "LEGIARTI000006907510"),), "mois"),
    Regle('AF_PLACES', AGREMENT, "Nombre de jeunes accueillis", "Motif demandé au-delà, alerte de dépassement", (
        Version("CASF, L. 421-5",
                "Trois au plus à titre permanent et continu, jeunes majeurs compris, sauf "
                "dérogation. Les relais ne comptent pas.", 3,
                verifie=True, source=LEGIFRANCE + "LEGIARTI000027572755"),), "places"),
    Regle('AF_RENOUVELLEMENT', AGREMENT, "Demande de renouvellement", "Échéance du dossier", (
        Version("CASF, D. 421-19",
                "Demande au moins trois mois avant la fin ; le Département le rappelle à "
                "l'intéressé au moins quatre mois avant.", 3,
                verifie=True, source=LEGIFRANCE + "LEGIARTI000044495894"),), "mois"),
    Regle('AF_SUSPENSION', AGREMENT, "Suspension de l'agrément", "Échéance du dossier", (
        Version("CASF, R. 421-24",
                "Quatre mois au plus.", 4,
                verifie=True, source=LEGIFRANCE + "LEGIARTI000028251536"),), "mois"),
    Regle('AF_STAGE', AGREMENT, "Stage préparatoire", "Point d'attention avant le premier accueil", (
        Version("CASF, L. 421-15 et D. 421-43",
                "Cent heures, dans les deux mois qui précèdent le premier accueil.", 100,
                verifie=True, source=LEGIFRANCE + "LEGIARTI000051418793"),),
          "heures"),
    Regle('AF_HONORABILITE', AGREMENT, "Contrôle d'honorabilité", "Point d'attention avant l'agrément", (
        Version("CASF, R. 133-7 et L. 133-6",
                "Attestation de moins de six mois pour le candidat et les personnes de treize "
                "ans et plus de son domicile, avant l'agrément puis au renouvellement.",
                verifie=True, source=LEGIFRANCE + "LEGIARTI000049854471"),)),
    Regle('AF_CONTROLE', AGREMENT, "Contrôle périodique des conditions d'accueil", "Échéance du dossier", (
        _loi("CASF, L. 421-3", "Au moins tous les trois ans (modalités fixées par décret).", 36),), "mois"),
    Regle('AF_RELAIS', AGREMENT, "Agrément limité aux accueils relais", "Type d'agrément", (
        _loi("CASF, L. 421-3-1", "Durée et renouvellement fixés par décret."),)),
    # ------------------------------------------------------------------ adoption
    Regle('ADO_INFORMATION', ADOPTION, "Information des candidats", "Échéance du dossier", (
        Version("CASF, R. 225-2",
                "Dans les deux mois de la demande.", 2,
                verifie=True, source=LEGIFRANCE + "LEGIARTI000053057125"),), "mois"),
    Regle('ADO_DECISION', ADOPTION, "Décision d'agrément : délai", "Échéance du dossier", (
        Version("CASF, L. 225-2",
                "Neuf mois à partir de la confirmation de la demande.", 9,
                verifie=True, source=LEGIFRANCE + "LEGIARTI000045205063"),), "mois"),
    Regle('ADO_AVIS', ADOPTION, "Avis conforme de la commission", "Agrément refusé à la saisie sans avis favorable", (
        Version("CASF, L. 225-2, R. 225-5 et R. 225-7",
                "Pas d'agrément sans avis favorable. La commission est aussi saisie avant un "
                "retrait ou une modification.",
                verifie=True, source=LEGIFRANCE + "LEGIARTI000045205063"),)),
    Regle('ADO_DUREE', ADOPTION, "Durée de l'agrément", "Fin de l'agrément", (
        Version("CASF, L. 225-2 et R. 224-17",
                "Cinq ans ; prend fin à l'arrivée d'un enfant, mais reste valable jusqu'au "
                "jugement pour un pupille placé.", 60,
                verifie=True, source=LEGIFRANCE + "LEGIARTI000045205063"),), "mois"),
    Regle('ADO_CONFIRMATION', ADOPTION, "Confirmation du projet", "Échéance du dossier", (
        Version("CASF, R. 225-7",
                "Chaque année.", 12,
                verifie=True, source=LEGIFRANCE + "LEGIARTI000053057101"),), "mois"),
    Regle('ADO_ENTRETIEN', ADOPTION, "Entretien pendant l'agrément", "Échéance du dossier", (
        Version("CASF, R. 225-7",
                "Au plus tard à la fin de la deuxième année.", 24,
                verifie=True, source=LEGIFRANCE + "LEGIARTI000053057101"),), "mois"),
    Regle('ADO_NOUVELLE_DEMANDE', ADOPTION, "Nouvelle demande après un refus ou un retrait", "Information sur le dossier", (
        Version("CASF, L. 225-5",
                "Trente mois après la décision.", 30,
                verifie=True, source=LEGIFRANCE + "LEGIARTI000006796848"),), "mois"),
    Regle('ADO_AGE', ADOPTION, "Âge des candidats", "Point d'attention", (
        Version("Code civil, 343 et 343-1",
                "Plus de vingt-six ans, ou un an de vie commune pour un couple.", 26,
                verifie=True, source=LEGIFRANCE + "LEGIARTI000045204971"),), "ans"),
    Regle('ADO_VIE_COMMUNE', ADOPTION, "Vie commune des couples", "Point d'attention", (
        Version("Code civil, 343",
                "Un an, ou plus de vingt-six ans chacun.", 12,
                verifie=True, source=LEGIFRANCE + "LEGIARTI000046372004"),), "mois"),
    Regle('ADO_ECART', ADOPTION, "Écart d'âge", "Point d'attention", (
        Version("CASF, L. 225-2",
                "Cinquante ans au plus entre le plus jeune candidat et l'enfant le plus jeune, "
                "sauf justes motifs.", 50,
                verifie=True, source=LEGIFRANCE + "LEGIARTI000045205063"),), "ans"),
    Regle('ADO_HONORABILITE', ADOPTION, "Contrôle d'honorabilité", "Point d'attention avant l'agrément", (
        Version("CASF, R. 133-7-1 et L. 133-6",
                "Le candidat présente une attestation de moins de six mois à la confirmation de "
                "sa demande, puis chaque année.",
                verifie=True, source=LEGIFRANCE + "LEGIARTI000053057069"),
        _loi("CASF, L. 225-2", "Candidat et personnes de plus de treize ans vivant à son domicile."))),
    # ------------------------------------------------------------------ pupilles
    Regle('PUP_DELAI', PUPILLES, "Admission : délai", "Admission refusée à la saisie avant ce délai", (
        Version("CASF, L. 224-4 et L. 224-8",
                "Après l'expiration de deux mois (1°, 2° et 4°). Pour les cas 5° et 6°, dès que "
                "le jugement est définitif.", 2,
                verifie=True, source=LEGIFRANCE + "LEGIARTI000032207612"),), "mois"),
    Regle('PUP_DELAI_PARENT', PUPILLES, "Admission : enfant remis par un seul parent", "Admission refusée à la saisie avant ce délai", (
        Version("CASF, L. 224-4, 3°",
                "Après l'expiration de six mois, si l'autre parent ne s'est pas manifesté.", 6,
                verifie=True, source=LEGIFRANCE + "LEGIARTI000032207612"),), "mois"),
    Regle('PUP_RECOURS', PUPILLES, "Recours contre l'arrêté d'admission", "Échéance et point d'attention", (
        Version("CASF, L. 224-8",
                "Trente jours après la réception de la notification.", 30,
                verifie=True, source=LEGIFRANCE + "LEGIARTI000046372138"),), "jours"),
    Regle('PUP_CONSEIL', PUPILLES, "Examen par le conseil de famille", "Échéance du dossier", (
        Version("CASF, L. 224-1",
                "Au moins une fois par an.", 12,
                verifie=True, source=LEGIFRANCE + "LEGIARTI000033463356"),), "mois"),
    Regle('PUP_CONSEIL_PREMIER', PUPILLES, "Premier examen par le conseil de famille", "Échéance du dossier", (
        Version("CASF, R. 224-12 à R. 224-14",
                "Deux mois après l'admission ; dès le titre provisoire pour les cas 3° et 4°.", 2,
                verifie=True, source=LEGIFRANCE + "LEGIARTI000006905452"),), "mois"),
    Regle('PUP_RECOURS_SUSPEND', PUPILLES, "Recours en cours contre l'admission", "Placement refusé à la saisie tant que le recours n'est pas terminé", (
        Version("CASF, R. 224-18, 1°",
                "Aucun projet d'adoption n'est examiné tant que la décision du tribunal n'est "
                "pas définitive.",
                verifie=True, source=LEGIFRANCE + "LEGIARTI000049624671"),)),
    Regle('PUP_ACCORD', PUPILLES, "Accord du conseil de famille à l'adoption", "Placement refusé à la saisie sans cet accord", (
        Version("CASF, L. 225-1 et R. 224-18 ; Code civil, 344 et 348-6",
                "Le tuteur choisit les adoptants avec l'accord du conseil de famille, donné "
                "avant le placement.",
                verifie=True, source=LEGIFRANCE + "LEGIARTI000049624671"),)),
    Regle('PUP_CONSENTEMENT', PUPILLES, "Consentement de l'enfant à son adoption", "Adoption refusée à la saisie sans ce consentement", (
        Version("Code civil, 349 et 350",
                "Plus de treize ans, jusqu'au jugement. Hors d'état de consentir : avis d'un "
                "administrateur ad hoc.", 13,
                verifie=True, source=LEGIFRANCE + "LEGIARTI000046372037"),), "ans"),
    Regle('DELAISSEMENT', PUPILLES, "Délaissement parental", "Prévu : requête en délaissement", (
        Version("Code civil, 381-1 et 381-2", "Absence de relations pendant un an.", 12, verifie=True, source=SOURCE_LOI_2026),
        _loi("Code civil, 381-1", "Peut être abaissé à huit mois si l'enfant a moins de trois ans.", 8)), "mois",
          couverte=False),
    Regle('SUPPLEANCE', PUPILLES, "Accueil de suppléance parentale", "Prévu : après les décrets", (
        _loi("CASF, L. 221-2-8 et L. 221-2-9", "Enfant de moins de trois ans confié à une famille agréée pour l'adoption, après "
             "commission. Entre en vigueur dix-huit mois après la publication."),), couverte=False),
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
