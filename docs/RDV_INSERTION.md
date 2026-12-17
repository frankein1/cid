<!-- docs/RDV_INSERTION.md -->
# Passerelle rdv-insertion

**État : présente, désactivée.** Vérifiée contre un rdv-insertion simulé (`connecteurs/test_rdv_insertion.py`), avec les formats relevés dans le code source officiel. Il reste à l'essayer sur l'environnement de démonstration de rdv-insertion, avec un compte délivré au Département.

rdv-insertion (GIP Plateforme de l'inclusion, code libre : https://github.com/gip-inclusion/rdv-insertion) convoque les allocataires du RSA à leurs RDV d'orientation et d'accompagnement : invitations par SMS, courriel ou courrier, prise de RDV en ligne, relances. Il ne fait pas de suivi social. CID garde le dossier, rdv-insertion les convocations. La passerelle évite de ressaisir l'un dans l'autre.

## Ce qu'elle fait

1. **Réception des avis.** rdv-insertion prévient CID à chaque RDV ou invitation créé, modifié ou supprimé (avis signés, « webhooks »). CID retrouve la fiche de la personne et affiche, dans **Parcours RSA → Convocations rdv-insertion**, la date, la catégorie (orientation, accompagnement), le lieu, l'agent et le statut (à venir, venu, absent, excusé, annulé), ainsi que les invitations envoyées (canal, lien ouvert, non remise).
   - Recherche de la fiche, dans l'ordre : lien déjà connu, code CID (identifiant interne au Département), NIR, n° CAF avec date de naissance, puis nom, prénom et date de naissance. Une correspondance n'est retenue que si elle est unique.
   - Sinon l'avis attend sur la page d'état, rubrique **À rapprocher** : l'administrateur saisit le code CID et les autres avis de la même personne suivent.
   - **Agenda du référent** : chaque RDV est aussi inscrit dans l'agenda CID du référent de la personne (référent de la fiche, sinon référent du dernier contrat RSA), en « Rendez-vous partenaire », domaine Insertion. Un déplacement, un changement de statut (venu, absent, excusé) ou une annulation dans rdv-insertion met le créneau à jour. CID n'envoie pas de rappel pour ces RDV : rdv-insertion le fait déjà. Sans référent, le RDV reste visible dans le parcours RSA seulement.
   - On ne garde de la personne que ce qui sert au rapprochement (nom, prénom, date de naissance, n° CAF, code). Les avis bruts sont effacés au bout de 30 jours.
2. **Invitation depuis CID** (facultative, réglage à part). Dans le parcours RSA, le bouton **Inviter via rdv-insertion** crée ou retrouve la personne dans rdv-insertion et l'invite par SMS et/ou courriel. CID envoie l'identité, la date de naissance, l'adresse, le téléphone, le courriel, le n° CAF, le NIR, le n° France Travail, le code CID et le courriel du référent (ajouté comme référent s'il a un compte rdv-insertion). Rien sur la situation sociale.

Chaque appel de CID est tracé dans **Journal des appels rdv-insertion** (qui, quand, quelle personne, résultat).

## Ce que l'API ne donne pas encore

Les **orientations** et les **contrats (CER)** saisis dans rdv-insertion ne sortent pas par l'API publique (décembre 2026). Ils ne sortent que par l'API réservée à la Plateforme de l'inclusion. Pour les récupérer, il faut le demander à l'équipe : rdv-insertion@inclusion.gouv.fr.

## Activer

1. **Réglages** (Administration → Réglages rdv-insertion) : environnement (démonstration puis production), numéro du Département, organisation par défaut ou une organisation par structure (Structures dans rdv-insertion), catégorie proposée par défaut. Deux cases distinctes : « Recevoir les avis » et « Inviter depuis CID ».
2. **Variables d'environnement** (secrets, jamais en base) :

| Variable | Contenu |
|---|---|
| `RDVI_SECRET_AVIS` | secret partagé convenu avec l'équipe rdv-insertion (signature des avis) |
| `RDVI_AGENT_EMAIL` | compte de service : un agent RDV-Solidarités du Département |
| `RDVI_AGENT_MOT_DE_PASSE` | son mot de passe |
| `RDVI_URL`, `RDVI_RDVS_URL` | facultatif : autres adresses que démonstration / production |

3. **Côté rdv-insertion** : écrire à l'équipe pour déclarer l'adresse des avis (affichée sur la page d'état, `/connecteurs/rdv-insertion/`), abonnements `rdv` et `invitation`, signature `hmac`, et convenir du secret. Le compte de service doit s'être connecté une fois à rdv-insertion et avoir autorisé l'application sur RDV-Solidarités.

La page **Passerelle rdv-insertion** (menu Paramétrage) montre ce qui manque, les personnes à rapprocher, les avis non traités et les derniers appels. Le bouton **Tester le compte de service** lit les organisations du Département.

## Fonctionnement technique

- Code : `connecteurs/rdv_insertion.py`, vues `connecteurs/views_rdv_insertion.py`.
- Avis : `POST /connecteurs/rdv-insertion/avis/`, en-tête `X-RDVI-Signature` = HMAC SHA-256 hexadécimal du corps. Corps `{"data": …, "meta": {"model": "Rdv" | "Invitation", "event": "created" | "updated" | "destroyed"}}`.
- Authentification de l'API : `POST {RDV-Solidarités}/api/v1/auth/sign_in` donne `access-token`, `client` et `uid` (24 h, gardés en cache 23 h ; nouvelle connexion automatique sur 401).
- Invitation : `POST /api/v1/organisations/{rdv_solidarites_organisation_id}/users/create_and_invite`, corps `{"user": {…, "invitation": {"motif_category": {"short_name": "rsa_orientation"}}}}`.
- Lien avec la passerelle RDV Service Public : les deux s'appuient sur RDV-Solidarités mais sont indépendantes ; un Département peut n'activer que l'une.
