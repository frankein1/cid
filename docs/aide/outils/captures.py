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

# docs/aide/outils/captures.py
"""
Captures d'écran des fiches d'aide « Bénéficiaires » (Playwright), sur la base de démonstration (init_demo),
avec runserver sur 127.0.0.1:8055 et les comptes de démonstration (docs/DONNEES_FICTIVES.md).
TW : dossier d'une compilation Tailwind locale (out.css et Font Awesome), car les captures se font hors ligne.
"""
import os
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _commun import B, OUT, RAW, lancer, page, prep, shot  # noqa: E402


def soumettre(pg, form_sel):
    pg.click(f'{form_sel} button[type=submit]'); pg.wait_for_load_state()


with sync_playwright() as p:
    nav=lancer(p)
    # ---------------- se connecter (page publique)
    pg=page(nav)
    pg.goto(B+'/login/'); prep(pg); pg.fill('input[name=username]','as1_mds1'); shot(pg,'connexion','01','input[name=username]')
    pg.goto(B+'/mot-de-passe-oublie/'); pg.fill('input[name=identifiant]','as1_mds1'); shot(pg,'connexion','02','input[name=identifiant]')
    pg.click('form button[type=submit]'); pg.wait_for_load_state(); shot(pg,'connexion','03')
    # mot de passe provisoire : changement obligatoire (compte as2_mds1 réinitialisé avant la capture)
    pv=page(nav)
    pv.goto(B+'/login/'); pv.fill('input[name=username]','as2_mds1'); pv.fill('input[name=password]', os.environ.get('MDP_PROVISOIRE','')); pv.click('form:has(input[name=username]) button[type=submit]')
    pv.wait_for_load_state(); shot(pv,'connexion','04','input[name=old_password]')
    # (la fiche « Chercher un bénéficiaire » n'a plus d'image : tout passe par l'annuaire)
    pg=page(nav, 'as1_mds1')
    # ---------------- créer
    shot(pg,'creer','01','#menu-beneficiaires')
    # la création passe par l'annuaire : recherche sans résultat, puis « Créer cet usager » (formulaire prérempli)
    pg.goto(B+'/beneficiaire/annuaire/?nom=FONTAINE&prenom=In%C3%A8s&date_naissance=1991-03-14')
    pg.click('a:has-text("Créer cet usager")'); pg.wait_for_load_state()
    pg.select_option('select[name=civilite]','MME'); pg.fill('input[name=nom]','FONTAINE'); pg.fill('input[name=prenom]','Inès')
    pg.select_option('select[name=marital_status]','CELIBATAIRE'); pg.fill('input[name=date_naissance]','14/03/1991')
    pg.fill('input[name=lieu_naissance]','Ville Centre'); pg.fill('input[name=telephone_mobile]','0600000000')
    pg.fill('textarea[name=adresse]','4 allée des Mimosas'); pg.fill('input[name=code_postal]','13813'); pg.fill('input[name=ville]','Adminville')
    pg.select_option('select[name=mds]', index=1); pg.wait_for_timeout(500)
    pg.check('input[name=confirme_creation]')
    shot(pg,'creer','02','select[name=civilite]'); shot(pg,'creer','03','#mainForm button[type=submit]')
    soumettre(pg,'#mainForm'); code=pg.url.rstrip('/').split('/')[-1]; assert code.startswith('BEN-'), pg.url
    shot(pg,'creer','04',None, top=True)
    # ---------------- famille
    shot(pg,'famille','01', f'a[href$="/beneficiaire/{code}/lien/ajouter/"]')
    pg.goto(f'{B}/beneficiaire/{code}/lien/ajouter/')
    pg.select_option('select[name=type_lien]','ENFANT'); pg.select_option('select[name=nouveau_civilite]','M.')
    pg.fill('input[name=nouveau_nom]','FONTAINE'); pg.fill('input[name=nouveau_prenom]','Yanis'); pg.fill('input[name=nouveau_date_naissance]','02/09/2016')
    if not pg.is_checked('input[name=vit_au_foyer]'): pg.check('input[name=vit_au_foyer]')
    pg.check('input[name=est_responsable_legal]')
    shot(pg,'famille','02','select[name=type_lien]'); shot(pg,'famille','03','input[name=nouveau_nom]')
    soumettre(pg,'form:has(select[name=type_lien])'); shot(pg,'famille','04',None, top=True)
    prep(pg); carte=pg.locator('text=Réseau Familial').first.locator('xpath=ancestor::div[contains(@class,"rounded")][1]')
    carte.scroll_into_view_if_needed(); carte.screenshot(path=f'{RAW}/famille_05.png'); Image.open(f'{RAW}/famille_05.png').convert('RGB').save(f'{OUT}/famille/05.jpg', quality=85)
    # ---------------- modifier
    pg.goto(f'{B}/beneficiaire/{code}/'); shot(pg,'modifier','01', f'a[href$="/beneficiaire/{code}/modifier/"]')
    pg.goto(f'{B}/beneficiaire/{code}/modifier/'); pg.fill('input[name=telephone_mobile]','0611223344')
    shot(pg,'modifier','02','input[name=telephone_mobile]')
    pg.fill('input[name=numero_caf]','1234567'); shot(pg,'modifier','03','input[name=numero_caf]')
    soumettre(pg,'#formModifier'); shot(pg,'modifier','04',None, top=True)
    # ---------------- sortie
    shot(pg,'sortie','01', f'a[href$="/beneficiaire/{code}/sortir/"]')
    shot(pg,'sortie','04', f'a[href$="/beneficiaire/{code}/deces/"]')
    pg.goto(f'{B}/beneficiaire/{code}/sortir/'); pg.fill('input[name=date_sortie]','31/10/2026'); pg.select_option('select[name=motif_sortie]','DEMENAGEMENT')
    pg.fill('textarea[name=detail_sortie]',"Déménagement dans le Var (fictif).")
    shot(pg,'sortie','02','select[name=motif_sortie]')
    soumettre(pg,'form:has(select[name=motif_sortie])'); shot(pg,'sortie','03',None, top=True)
    shot(pg,'sortie','05', f'a[href$="/beneficiaire/{code}/reactiver/"]')
    pg.goto(f'{B}/beneficiaire/{code}/reactiver/'); shot(pg,'sortie','06','form button[type=submit].bg-green-600')
    # ---------------- transférer (agent de la MDS TEST 02)
    pg=page(nav, 'as1_mds2')
    pg.goto(B+'/beneficiaire/FAM6-KEV/'); shot(pg,'transferer','01','a[href$="/beneficiaire/FAM6-KEV/transferer/"]')
    pg.goto(B+'/beneficiaire/FAM6-KEV/transferer/'); shot(pg,'transferer','02','select[name=mds_destination]')
    shot(pg,'transferer','03','form button[type=submit].bg-amber-600')
    pg.click('form button[type=submit].bg-amber-600'); pg.wait_for_load_state(); shot(pg,'transferer','04',None, top=True)
    print('code créé', code)
