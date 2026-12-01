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

# =============================================================================
# © AGPL3 - CID - Developpeur : Frederic COTTA
# Assistance technique: l'IA
# Interdiction de réutilisation commerciale
# =============================================================================

# cid/urls.py 
"""
URL configuration for cid project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import TemplateView
from django.contrib.auth import views as auth_views
from core.views.vins import run_install
from core import views as core_views

from core import views_proconnect  # noqa: E402

urlpatterns = [
    # ----------------------------------------------------
    # AUTHENTIFICATION
    # Utilise 'login.html' à la racine de /templates/
    # ----------------------------------------------------
    path("init-render/", run_install),
    path('login/', views_proconnect.Connexion.as_view(), name='login'),
    path('logout/', views_proconnect.deconnexion, name='logout'),
    path('connexion/proconnect/', views_proconnect.connexion, name='proconnect_connexion'),
    path('connexion/proconnect/retour/', views_proconnect.retour, name='proconnect_retour'),
    
   
    #path(
#        'accounts/login/', 
#        auth_views.LoginView.as_view(template_name='login.html'), # <-- CORRECTION ICI
#        name='login'
#    ),
    
    # Déconnexion (la redirection sera gérée par settings.LOGOUT_REDIRECT_URL)
#    path('accounts/logout/', auth_views.LogoutView.as_view(), name='logout'),
     
    # ----------------------------------------------------
    # URLS PRINCIPALES
    # ----------------------------------------------------
    path('admin/', admin.site.urls),
    path('', core_views.accueil, name='accueil'),
    path('beneficiaire/', include('beneficiaire.urls')),
    path('', include('core.urls')),
    path('ged/', include('ged.urls')),
    path('mds/', include('mds.urls')),
    path('planning/', include('planning.urls')),
    path('AidFi/', include('AidFi.urls')),
    path('messagerie/', include('messagerie.urls')),
    path('ru/', include('ru.urls')),
    path('adultevul/', include('adultevul.urls')),
    path('connecteurs/', include('connecteurs.urls')),
    path('partenaires/', include('partenaires.urls')),
    path('protection-enfance/', include('protection_enfance.urls')),
    path('insertion/', include('insertion.urls')),
    path('logement/', include('logement.urls')),
]

# Servir les fichiers media en développement
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
