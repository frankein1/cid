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


# core/parametres_import.py
"""
Import général des paramètres du Département, en un seul fichier CSV (séparateur « ; ») :

    modele;champ;valeur;libelle
    IdentiteDepartement;nom;Département de …;Nom du Département
    IdentiteDepartement;tribunaux;"Tribunal judiciaire de …
    Tribunal judiciaire de …";Tribunaux judiciaires
    ParametresAides;secours_montant_urgence;46;…

Tout ce qui est propre à un Département (identité, adresses, règles du RDAS, plafonds) se règle ainsi,
sans toucher au code. La colonne « libelle » n'est qu'une aide à la lecture : elle est ignorée à l'import.
Une valeur vide efface le paramètre. Un modèle, un champ ou une valeur invalide : rien n'est enregistré.

Pour ajouter un modèle de paramètres (une seule fiche par modèle) : l'inscrire dans MODELES.
"""
import csv
import io

from django.apps import apps
from django.db import models, transaction

# nom court dans le fichier : « app.Modele »
MODELES = {
    'IdentiteDepartement': 'core.IdentiteDepartement',
    'ParametresAides': 'AidFi.ParametresAides',
    'ParametresRSA': 'insertion.ParametresRSA',
    'ParametresRDVSP': 'connecteurs.ParametresRDVSP',
    'VocabulaireTerritoire': 'core.VocabulaireTerritoire',
    'ParametresEnfance': 'protection_enfance.ParametresEnfance',
}
COLONNES = ['modele', 'champ', 'valeur', 'libelle']


class ErreurImport(ValueError):
    """Fichier refusé : le message dit quelle ligne corriger."""


def champs(modele):
    """Les champs qu'un fichier peut régler : valeurs simples saisies par un humain (ni clé, ni date technique)."""
    return [f for f in modele._meta.concrete_fields
            if f.editable and not f.primary_key and not f.is_relation
            and not isinstance(f, (models.DateTimeField, models.BinaryField))]


def _fiche(modele):
    return modele.objects.order_by('pk').first()


def _texte(champ, valeur):
    if valeur is None:
        return ""
    if isinstance(champ, models.BooleanField):
        return "1" if valeur else "0"
    return str(valeur)


def exporter():
    """Le fichier complet, avec les valeurs actuelles : à modifier puis réimporter (ou à donner à un autre
    Département comme point de départ)."""
    sortie = io.StringIO()
    w = csv.writer(sortie, delimiter=';', lineterminator='\n')
    w.writerow(COLONNES)
    for nom, chemin in MODELES.items():
        modele = apps.get_model(chemin)
        fiche = _fiche(modele)
        for champ in champs(modele):
            valeur = getattr(fiche, champ.attname) if fiche else champ.get_default()
            w.writerow([nom, champ.name, _texte(champ, valeur), str(champ.verbose_name)])
    return "﻿" + sortie.getvalue()           # BOM : le fichier s'ouvre correctement dans Excel


def _decoder(contenu):
    if isinstance(contenu, str):
        return contenu
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return contenu.decode(enc)
        except UnicodeDecodeError:
            continue
    raise ErreurImport("Fichier illisible : enregistrez-le en CSV UTF-8.")


def lire(contenu):
    """Vérifie tout le fichier et renvoie les réglages [(modele, champ, valeur)]. Lève ErreurImport sinon."""
    lignes = list(csv.DictReader(io.StringIO(_decoder(contenu).lstrip("﻿")), delimiter=';'))
    if lignes and not {'modele', 'champ', 'valeur'} <= set(lignes[0]):
        raise ErreurImport("Colonnes attendues : modele;champ;valeur (séparateur point-virgule).")
    reglages = []
    for n, ligne in enumerate(lignes, start=2):
        nom = (ligne.get('modele') or '').strip()
        if not nom:
            continue                                 # ligne vide
        if nom not in MODELES:
            raise ErreurImport(f"Ligne {n} : modèle inconnu « {nom} ».")
        modele = apps.get_model(MODELES[nom])
        nom_champ = (ligne.get('champ') or '').strip()
        champ = next((c for c in champs(modele) if c.name == nom_champ), None)
        if champ is None:
            raise ErreurImport(f"Ligne {n} : champ inconnu « {nom_champ} » pour {nom}.")
        brut = (ligne.get('valeur') or '').strip()
        if not brut and not champ.null and not champ.blank and not champ.has_default():
            raise ErreurImport(f"Ligne {n} : {nom}.{nom_champ} ne peut pas être vide.")
        try:
            if brut:
                valeur = champ.to_python(brut)
            elif champ.null:
                valeur = None
            elif isinstance(champ, (models.CharField, models.TextField)):
                valeur = ''
            else:
                valeur = champ.get_default()
            if valeur not in (None, ''):
                champ.run_validators(valeur)
                if champ.choices and valeur not in {c[0] for c in champ.flatchoices}:
                    raise ValueError
        except Exception:
            raise ErreurImport(f"Ligne {n} : valeur « {brut} » invalide pour {nom}.{nom_champ}.")
        reglages.append((modele, champ.attname, valeur))
    return reglages


def importer(contenu):
    """Importe le fichier (tout ou rien). Renvoie le nombre de paramètres enregistrés."""
    reglages = lire(contenu)
    with transaction.atomic():
        fiches = {}
        for modele, attname, valeur in reglages:
            fiche = fiches.get(modele) or _fiche(modele) or modele()
            setattr(fiche, attname, valeur)
            fiches[modele] = fiche
        for fiche in fiches.values():
            fiche.save()
    return len(reglages)
