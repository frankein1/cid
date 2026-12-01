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

# ged/urls.py
from django.urls import path
from . import views

app_name = 'ged'

urlpatterns = [
    path('chiffrement/', views.etat_chiffrement, name='etat_chiffrement'),
    # ==========================================================================
    # DOCUMENTS LIÉS À UN BÉNÉFICIAIRE (Contexte spécifique)
    # ==========================================================================
    
    path('beneficiaires/<str:code_interne>/upload/', 
     views.DocumentUploadView.as_view(), 
     name='document_upload'), # J'ai harmonisé le nom ici (document_upload)

    path('beneficiaires/<str:code_interne>/documents/', 
     views.DocumentListView.as_view(), 
     name='beneficiary_documents'),
    
    # ==========================================================================
    # GESTION GÉNÉRALE DES DOCUMENTS
    # ==========================================================================
    
    path('documents/', 
         views.DocumentListView.as_view(), 
         name='document_list'),
         
    path('documents/<int:pk>/', 
         views.DocumentDetailView.as_view(), 
         name='document_detail'),
         
    path('documents/<int:pk>/edit/', 
         views.DocumentUpdateView.as_view(), 
         name='document_edit'),
    
    path('document-types/<int:pk>/edit/', 
         views.DocumentTypeUpdateView.as_view(), 
         name='document_type_edit'),
         
    path('documents/<int:pk>/delete/', 
         views.DocumentDeleteView.as_view(), 
         name='document_delete'),
         
    # Action spécifique de téléchargement (Stream de fichier)
    path('documents/<int:pk>/download/', 
         views.DownloadDocumentView.as_view(), 
         name='download_document'),
         
    path('documents/<int:pk>/validate/', 
         views.validate_document, 
         name='validate_document'),
             
    # ==========================================================================
    # CONFIGURATION / TYPES DE DOCUMENTS (Accès réservé MDS_Cadres / DITAS)
    # ==========================================================================
    
    path('document-types/', 
         views.DocumentTypeListView.as_view(), 
         name='document_type_list'),
         
    path('document-types/create/', 
         views.DocumentTypeCreateView.as_view(), 
         name='document_type_create'),
         
    path('document-types/<int:pk>/edit/', 
         views.DocumentTypeUpdateView.as_view(), 
         name='document_type_edit'),
]
