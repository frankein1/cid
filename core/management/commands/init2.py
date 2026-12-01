# =============================================================================
# CID - Application web pour les Maisons départementales de la solidarité
# Copyright (C) 2026 Frederic COTTA
# Assistance technique : IA
#
# SPDX-License-Identifier: AGPL-3.0-or-later
#
# Ce programme est un logiciel libre : vous pouvez le redistribuer et/ou le
# modifier selon les termes de la Licence Publique Générale Affero GNU publiée
# par la Free Software Foundation, soit la version 3 de la licence, soit (à
# votre gré) toute version ultérieure.
#
# Ce programme est distribué dans l'espoir qu'il sera utile, mais SANS AUCUNE
# GARANTIE. Voir le fichier LICENCE.md ou <https://gnu.org> pour
# plus de détails.
# =============================================================================

from django.core.management.base import BaseCommand

from core.management.commands.init_demo import mot_de_passe, renommer_comptes_demo   # comptes de démo
from django.contrib.auth import get_user_model
from django.utils import timezone
from mds.models import MDS, UserMDSProfile, MDSReception
from core.models import Profil
from beneficiaire.models import Beneficiaire, LienFamilial
from datetime import date, time, timedelta

User = get_user_model()

class Command(BaseCommand):
    help = "Initialisation des données de test (agents, familles, salles) – âges réalistes et liens bidirectionnels"

    def handle(self, *args, **options):
        renommer_comptes_demo()   # anciens identifiants (kchef, asmith…) → rôle_structure
        self.stdout.write("🚀 Création des données de test")

        # ==========================================================
        # 1. Récupération de la MDS de test
        # ==========================================================
        mds, _ = MDS.objects.get_or_create(
            code_mds="MDSTEST1",
            defaults={
                "nom": "MDS TEST 01",
                "adresse": "12 rue des Amandiers",
                "code_postal": "13110",
                "ville": "Port-de-Bouc",
                "telephone": "0491450000",
                "email": "mds.test@example.com",
                "active": True,
                "date_ouverture": timezone.now().date(),
            }
        )
        self.stdout.write(f"✅ MDS : {mds.code_mds} - {mds.nom}")

        # ==========================================================
        # 2. Création des salles
        # ==========================================================
        salles_data = [
            {"nom": "Salle Permanence A", "capacite": 3, "type": "BUREAU"},
            {"nom": "Salle Permanence B", "capacite": 3, "type": "BUREAU"},
            {"nom": "Salle Permanence C", "capacite": 3, "type": "BUREAU"},
            {"nom": "Salle Permanence D (grande)", "capacite": 6, "type": "BUREAU"},
            {"nom": "Salle Réunion", "capacite": 19, "type": "REUNION"},
            {"nom": "CCAS de Saint-Mitre", "capacite": 2, "type": "EXTERNE", "est_externe": True},
            {"nom": "École Jean Jaurès", "capacite": 4, "type": "EXTERNE", "est_externe": True},
        ]

        for s in salles_data:
            salle, created = MDSReception.objects.get_or_create(
                mds=mds,
                nom=s["nom"],
                defaults={
                    "capacite": s["capacite"],
                    "type_salle": s["type"],
                    "actif": True,
                    "est_externe": s.get("est_externe", False),
                    "horaire_debut": time(9, 0),
                    "horaire_fin": time(17, 0),
                    "disponible_lundi": True,
                    "disponible_mardi": True,
                    "disponible_mercredi": True,
                    "disponible_jeudi": True,
                    "disponible_vendredi": True,
                }
            )
            self.stdout.write(f"   {'✅ Créée' if created else '📌 Existe'} : {salle.nom} (cap. {salle.capacite})")

        # ==========================================================
        # 3. Création des utilisateurs (agents)
        # ==========================================================
        profils = {
            "agent_social": "MDS_AGENTS_SOCIAUX",
            "agent_administratif": "MDS_ADMINISTRATIFS",
            "cadre": "MDS_CADRES",
        }

        agents_data = [
            ("as1_mds1", "Agent Social 1", "agent_social", False),
            ("as2_mds1", "Agent Social 2", "agent_social", False),
            ("as3_mds1", "Agent Social 3", "agent_social", False),
            ("aa1_mds1", "Agent Admin 1", "agent_administratif", False),
            ("aa2_mds1", "Agent Admin 2", "agent_administratif", False),
            ("cadre_mds1", "Cadre MDS 1", "cadre", False),
            ("chef_mds1", "Responsable MDS 1", "cadre", True),
        ]

        for username, fullname, profil_key, est_proprietaire in agents_data:
            parts = fullname.split()
            prenom = parts[0]
            nom = " ".join(parts[1:]) if len(parts) > 1 else "Agent"

            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "first_name": prenom,
                    "last_name": nom,
                    "email": f"{username}@test.fr",
                    "is_active": True,
                    "matricule": username.upper(),
                }
            )
            if created:
                user.set_password(mot_de_passe())
                user.save()

            profil_code = profils[profil_key]

            # Profil CORE (rattrapage aussi pour les comptes déjà existants)
            profil = Profil.objects.filter(code=profil_code).first()
            if profil and not user.profils.filter(pk=profil.pk).exists():
                user.profils.add(profil)

            ump, _ = UserMDSProfile.objects.get_or_create(
                user=user,
                mds=mds,
                defaults={
                    "principale": True,
                    "actif": True,
                    "peut_gerer_utilisateurs": est_proprietaire,
                    # fonction (directeur, adjoint prévention…) : posée par init_demo.organiser_mds_demo
                }
            )
            ump.save()  # déclenche l'auto-attribution des droits locaux pour les cadres

            # Le chef de service devient directeur de la MDS si le poste est vacant
            if est_proprietaire and not mds.responsable:
                mds.responsable = user
                mds.save(update_fields=["responsable"])

            self.stdout.write(f"   {'✅ Créé' if created else '📌 Existe'} : {username} ({fullname}) – {profil_code}")

        # ==========================================================
        # 4. Création des bénéficiaires (familles avec âges réalistes)
        # ==========================================================
        def create_beneficiaire(nom, prenom, role, mds, code_interne_prefix, age_ans=None, marital_status=None):
            if age_ans is not None:
                date_naiss = date.today() - timedelta(days=365 * age_ans)
            else:
                date_naiss = date.today() - timedelta(days=365 * 30)

            code = f"{code_interne_prefix}-{prenom[:3].upper()}"
            benef, created = Beneficiaire.objects.get_or_create(
                code_interne=code,
                defaults={
                    "nom": nom.upper(),
                    "prenom": prenom,
                    "civilite": "M." if role == "pere" else "MME",
                    "date_naissance": date_naiss,
                    "adresse": "1 rue de la MDS",
                    "code_postal": "13110",
                    "ville": "Port-de-Bouc",
                    "mds": mds,
                    "statut": "ACTIF",
                    "marital_status": marital_status,
                }
            )
            if created:
                age_msg = f" – {age_ans} ans" if age_ans else ""
                self.stdout.write(f"   ✅ {prenom} {nom.upper()} ({code}){age_msg}")
            return benef

        # ----------------------------------------------------------
        # Famille 1 : monoparentale (père 42 ans, enfants 12 et 8 ans)
        # ----------------------------------------------------------
        pere = create_beneficiaire("MONOP", "Jean", "pere", mds, "FAM1", 42)
        enfant1 = create_beneficiaire("MONOP", "Lucas", "enfant", mds, "FAM1", 12)
        enfant2 = create_beneficiaire("MONOP", "Emma", "enfant", mds, "FAM1", 8)

        LienFamilial.objects.get_or_create(personne_a=pere, personne_b=enfant1, type_lien="ENFANT", defaults={"vit_au_foyer": True})
        LienFamilial.objects.get_or_create(personne_a=pere, personne_b=enfant2, type_lien="ENFANT", defaults={"vit_au_foyer": True})

        # ----------------------------------------------------------
        # Famille 2 : recomposée
        # ----------------------------------------------------------
        pere2 = create_beneficiaire("RECOMP", "Paul", "pere", mds, "FAM2", 44)
        mere2 = create_beneficiaire("RECOMP", "Sophie", "mere", mds, "FAM2", 40)
        enfant_paul1 = create_beneficiaire("RECOMP", "Tom", "enfant", mds, "FAM2", 14)
        enfant_paul2 = create_beneficiaire("RECOMP", "Lea", "enfant", mds, "FAM2", 10)
        enfant_commun = create_beneficiaire("RECOMP", "Sacha", "enfant", mds, "FAM2", 5)
        nouvelle_compagne = create_beneficiaire("RECOMP", "Julie", "conjointe", mds, "FAM2", 38)

        # Liens parents → enfants
        LienFamilial.objects.get_or_create(personne_a=pere2, personne_b=enfant_paul1, type_lien="ENFANT", defaults={"vit_au_foyer": False})
        LienFamilial.objects.get_or_create(personne_a=pere2, personne_b=enfant_paul2, type_lien="ENFANT", defaults={"vit_au_foyer": False})
        LienFamilial.objects.get_or_create(personne_a=mere2, personne_b=enfant_paul1, type_lien="ENFANT", defaults={"vit_au_foyer": True})
        LienFamilial.objects.get_or_create(personne_a=mere2, personne_b=enfant_paul2, type_lien="ENFANT", defaults={"vit_au_foyer": True})
        LienFamilial.objects.get_or_create(personne_a=pere2, personne_b=enfant_commun, type_lien="ENFANT", defaults={"vit_au_foyer": True})
        LienFamilial.objects.get_or_create(personne_a=pere2, personne_b=nouvelle_compagne, type_lien="CONJOINT", defaults={"vit_au_foyer": True})
        LienFamilial.objects.get_or_create(personne_a=nouvelle_compagne, personne_b=pere2, type_lien="CONJOINT", defaults={"vit_au_foyer": True})

        # ----------------------------------------------------------
        # Famille 3 : classique (parents 40/38 ans, enfants 15, 9, 4 ans)
        # ----------------------------------------------------------
        pere3 = create_beneficiaire("CLASSIC", "Marc", "pere", mds, "FAM3", 40, "MARIE")
        mere3 = create_beneficiaire("CLASSIC", "Claire", "mere", mds, "FAM3", 38, "MARIE")
        enfant3a = create_beneficiaire("CLASSIC", "Hugo", "enfant", mds, "FAM3", 15)
        enfant3b = create_beneficiaire("CLASSIC", "Chloe", "enfant", mds, "FAM3", 9)
        enfant3c = create_beneficiaire("CLASSIC", "Louis", "enfant", mds, "FAM3", 4)

        # Liens parents → enfants
        LienFamilial.objects.get_or_create(personne_a=pere3, personne_b=enfant3a, type_lien="ENFANT", defaults={"vit_au_foyer": True})
        LienFamilial.objects.get_or_create(personne_a=pere3, personne_b=enfant3b, type_lien="ENFANT", defaults={"vit_au_foyer": True})
        LienFamilial.objects.get_or_create(personne_a=pere3, personne_b=enfant3c, type_lien="ENFANT", defaults={"vit_au_foyer": True})
        LienFamilial.objects.get_or_create(personne_a=mere3, personne_b=enfant3a, type_lien="ENFANT", defaults={"vit_au_foyer": True})
        LienFamilial.objects.get_or_create(personne_a=mere3, personne_b=enfant3b, type_lien="ENFANT", defaults={"vit_au_foyer": True})
        LienFamilial.objects.get_or_create(personne_a=mere3, personne_b=enfant3c, type_lien="ENFANT", defaults={"vit_au_foyer": True})

        # Liens conjoints (bidirectionnels)
        LienFamilial.objects.get_or_create(personne_a=pere3, personne_b=mere3, type_lien="CONJOINT", defaults={"vit_au_foyer": True})
        LienFamilial.objects.get_or_create(personne_a=mere3, personne_b=pere3, type_lien="CONJOINT", defaults={"vit_au_foyer": True})

        # ----------------------------------------------------------
        # Démo API Particulier (bac à sable) : identités FICTIVES publiées par
        # l'État dans le dépôt datagouv/apistration (mocks/payloads). Elles seules
        # obtiennent une réponse du bac à sable.
        # ----------------------------------------------------------
        demo_api = [
            # code, civilité, nom (usage), nom de naissance, prénom(s), naissance, INSEE commune, n° France Travail
            ("API-SAM", "M.", "MARTIN", "", "Samuel", date(1980, 9, 20), "08480", "123456A"),   # RSA et prime d'activité majorés
            ("API-JUL", "M.", "BERNANRD", "", "Julien", date(1979, 2, 27), "13090", ""),         # QF 1050 (2 enfants), C2S
            ("API-MAX", "M.", "BERNANRD", "", "Maxime", date(2015, 9, 1), "13090", ""),          # enfant, C2S
            ("API-FRA", "M.", "LALANNE", "", "Francis Gerard", date(2002, 11, 1), "08480", ""),  # ASF
            ("API-PIE", "M.", "DUPONT", "MARTIN", "Pierre Richard", date(1987, 12, 1), "08480", "123461A"),  # AAH ; désinscrit FT
        ]
        demo = {}
        for code, civ, nom, nom_naiss, prenom, naissance, insee, ft in demo_api:
            benef, created = Beneficiaire.objects.get_or_create(
                code_interne=code,
                defaults={
                    "civilite": civ, "nom": nom, "nom_naissance": nom_naiss, "prenom": prenom,
                    "date_naissance": naissance, "code_insee_naissance": insee, "code_pays_naissance": "99100",
                    "numero_france_travail": ft or None,
                    "adresse": "1 rue de la MDS", "code_postal": "13110", "ville": "Port-de-Bouc",
                    "mds": mds, "statut": "ACTIF",
                },
            )
            demo[code] = benef
            if created:
                self.stdout.write(f"   ✅ Démo API : {prenom} {nom} ({code})")
        LienFamilial.objects.get_or_create(personne_a=demo["API-JUL"], personne_b=demo["API-MAX"],
                                           type_lien="ENFANT", defaults={"vit_au_foyer": True})

        # ----------------------------------------------------------
        # Annuaire des partenaires : contacts FICTIFS (domaine exemple.fr, réservé aux exemples)
        # ----------------------------------------------------------
        from partenaires.models import Partenaire
        for organisme, thematique, prenom, nom, fonction, email, ville in [
            ("Bailleur social Les Pins (fictif)", "LOGEMENT", "Claire", "Durand", "Chargée de gestion locative",
             "c.durand@exemple.fr", "Port-de-Bouc"),
            ("Centre médico-psychologique (fictif)", "SANTE", "Marc", "Lefort", "Infirmier coordinateur",
             "m.lefort@exemple.fr", "Martigues"),
            ("Collège Jean Moulin (fictif)", "SCOLARITE", "Inès", "Benali", "Conseillère principale d'éducation",
             "cpe.college@exemple.fr", "Port-de-Bouc"),
        ]:
            Partenaire.objects.get_or_create(organisme=organisme, defaults={
                "thematique": thematique, "prenom_contact": prenom, "nom_contact": nom, "fonction": fonction,
                "email": email, "ville": ville, "mds_origine": mds})

        # ----------------------------------------------------------
        # Protection de l'enfance : comptes de démonstration et une IP fictive
        # ----------------------------------------------------------
        for username, prenom, nom, code, dans_mds in [
            ("pmi_mds1", "Agent", "PMI 1", "MDS_PMI_INFANTILE", True),
            ("crip_c1", "Agent", "CRIP 1", "CRIP", False),
            ("ief_p1", "Inspecteur", "Enfance famille 1", "PIEF", False),
        ]:
            u, cree = User.objects.get_or_create(username=username, defaults={
                "first_name": prenom, "last_name": nom, "email": f"{username}@test.fr",
                "is_active": True, "matricule": username.upper()})
            if cree:
                u.set_password(mot_de_passe())
                u.save()
            profil = Profil.objects.filter(code=code).first()
            if profil and not u.profils.filter(pk=profil.pk).exists():
                u.profils.add(profil)
            if dans_mds:
                UserMDSProfile.objects.get_or_create(user=u, mds=mds, defaults={"principale": True, "actif": True})
            self.stdout.write(f"   {'✅ Créé' if cree else '📌 Existe'} : {username} – {code}")

        from protection_enfance.models import EnfantIP, HistoriqueAction, InformationPreoccupante
        if not InformationPreoccupante.objects.filter(famille=pere3).exists():
            crip = User.objects.get(username="crip_c1")
            ip = InformationPreoccupante.objects.create(
                date_reception_crip=timezone.localdate() - timedelta(days=20), recue_par=crip, cree_par=crip,
                origine="EDUCATION", niveau_urgence="COURANTE", famille=pere3, mds=mds,
                description="Données fictives de démonstration : absences répétées et fatigue signalées par l'école.",
                signalant_qualite="Directrice d'école (fictif)", signalant_nom="Mme Exemple",
                statut="TRANSMISE_MDS", date_transmission_mds=timezone.now())
            for e in (enfant3a, enfant3b, enfant3c):
                EnfantIP.objects.create(ip=ip, beneficiaire=e, nom=e.nom, prenom=e.prenom, date_naissance=e.date_naissance)
            HistoriqueAction.objects.create(information=ip, action="IP de démonstration créée (init2)", user=crip)
            from protection_enfance.services.ip_famille import completer_depuis_dossier
            completer_depuis_dossier(ip)   # adultes (parents) et « vit chez » repris du dossier
            self.stdout.write(f"   ✅ IP de démonstration {ip.numero} (famille CLASSIC)")

        self.stdout.write(self.style.SUCCESS("\n🎉 Données de test créées avec succès"))
