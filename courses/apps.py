from django.apps import AppConfig


class CoursesConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'courses'
    verbose_name = "Учебная мастерская"

    def ready(self):
        from . import notice_events
        from . import public_ids
