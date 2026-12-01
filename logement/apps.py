# logement/apps.py
from django.apps import AppConfig


class LogementConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'logement'
    verbose_name = 'Logement'
