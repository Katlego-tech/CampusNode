from django.apps import AppConfig

class TicketsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'tickets'

    def ready(self):
        """
        Import signals when the app is loaded to ensure
        Profile automation works.
        """
        import tickets.signals