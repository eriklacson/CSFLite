from django.apps import AppConfig


class AssessmentsConfig(AppConfig):
    name = "csflite.assessments"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self):
        from csflite.assessments import lookup

        lookup.load_at_startup()  # F-9: a bad file stops the app here
