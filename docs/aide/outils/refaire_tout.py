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

# docs/aide/outils/refaire_tout.py
"""
Refait toutes les captures de l'aide : python docs/aide/outils/refaire_tout.py [captures_ip captures_ru …]
Chaque script part d'une copie neuve de la base de démonstration (PostgreSQL local, jamais une base en service) et a
son propre serveur : ils tournent donc plusieurs à la fois sans se gêner.

À préparer une fois :
- une base locale (variables ALWAYSDATA_*, utilisateur autorisé à créer des bases) avec migrate, install, init2, init_demo ;
- TW : dossier avec out.css (Tailwind) et node_modules (voir _commun.py) ; CHROME : chemin de Chrome si besoin.
"""
import os
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[2]
MODELE = os.environ.get("ALWAYSDATA_NAME", "cid")
HOTE = os.environ.get("ALWAYSDATA_HOST", "127.0.0.1")
JOURNAUX = Path(os.environ.get("RAW", "/tmp/captures_aide"))


COPIE = "captures_aide_modele"
# Compte super-administrateur des captures, et le mot « UAGAF » que les fiches d'aide emploient pour le service de contrôle.
PREPARER = """
from core.models import User, VocabulaireTerritoire
u, _ = User.objects.get_or_create(username="captures_admin", defaults=dict(
    first_name="Super", last_name="Administrateur", is_staff=True, is_superuser=True, matricule="CAPTURES"))
u.set_password("{mdp}"); u.save()
VocabulaireTerritoire.objects.update_or_create(pk=1, defaults=dict(controle="UAGAF", controle_feminin=True))
""".replace("{mdp}", os.environ.get("MDP_DEMO", "demo123&"))


def psql(requete):
    env = {**os.environ, "PGPASSWORD": os.environ["ALWAYSDATA_PASSWORD"]}
    subprocess.run(["psql", "-q", "-v", "ON_ERROR_STOP=1", "-h", HOTE, "-U", os.environ["ALWAYSDATA_USER"], "-d", "postgres", "-c", requete],
                   env=env, check=True)


def refaire(numero, nom):
    base, port = f"captures_aide_{numero}", 8100 + numero
    raw = JOURNAUX / nom
    raw.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "ALWAYSDATA_NAME": base, "CID_URL": f"http://127.0.0.1:{port}", "RAW": str(raw),
           "GED_STOCKAGE_TEMPORAIRE": "1"}
    env["CAPTURE_ADMIN"] = "captures_admin"
    env["EMAIL_BACKEND"] = "django.core.mail.backends.locmem.EmailBackend"  # les courriels restent en mémoire, rien ne part
    if nom == "captures":  # la fiche « Se connecter » montre un mot de passe provisoire
        code = ("from core.models import User; from core.mot_de_passe import reinitialiser; "
                "print('MDP=' + reinitialiser(User.objects.get(username='as2_mds1')))")
        sortie = subprocess.run([sys.executable, "manage.py", "shell", "-c", code], cwd=RACINE, env=env,
                                capture_output=True, text=True, check=True).stdout
        env["MDP_PROVISOIRE"] = sortie.split("MDP=")[1].split()[0]
    with open(raw / "serveur.log", "w") as journal:
        serveur = subprocess.Popen([sys.executable, "manage.py", "runserver", "--noreload", f"127.0.0.1:{port}"],
                                   cwd=RACINE, env=env, stdout=journal, stderr=journal)
        try:
            for _ in range(60):
                try:
                    urllib.request.urlopen(f"http://127.0.0.1:{port}/login/", timeout=5)
                    break
                except OSError:
                    time.sleep(1)
            r = subprocess.run([sys.executable, str(ICI / f"{nom}.py")], cwd=RACINE, env=env, capture_output=True, text=True)
        finally:
            serveur.terminate()
            serveur.wait()
    (raw / "script.log").write_text(r.stdout + r.stderr)
    print(f"{'OK   ' if r.returncode == 0 else 'ÉCHEC'} {nom} : {r.stdout.count('ok ')} captures"
          + ("" if r.returncode == 0 else "\n" + r.stderr[-700:]), flush=True)
    return r.returncode == 0


if __name__ == "__main__":
    noms = sys.argv[1:] or sorted(f.stem for f in ICI.glob("captures*.py"))
    psql(f"DROP DATABASE IF EXISTS {COPIE}")
    psql(f"CREATE DATABASE {COPIE} TEMPLATE {MODELE}")
    subprocess.run([sys.executable, "manage.py", "shell", "-c", PREPARER], cwd=RACINE, check=True, stdout=subprocess.DEVNULL,
                   env={**os.environ, "ALWAYSDATA_NAME": COPIE})
    for i in range(len(noms)):  # copies faites d'avance : le modèle ne doit avoir aucune connexion ouverte
        psql(f"DROP DATABASE IF EXISTS captures_aide_{i}")
        psql(f"CREATE DATABASE captures_aide_{i} TEMPLATE {COPIE}")
    try:
        with ThreadPoolExecutor(int(os.environ.get("EN_PARALLELE", "3"))) as ex:
            resultats = list(ex.map(refaire, range(len(noms)), noms))
    finally:
        for i in range(len(noms)):
            psql(f"DROP DATABASE IF EXISTS captures_aide_{i} WITH (FORCE)")
        psql(f"DROP DATABASE IF EXISTS {COPIE} WITH (FORCE)")
    sys.exit(0 if all(resultats) else 1)
