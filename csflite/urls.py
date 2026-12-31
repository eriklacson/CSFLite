"""URL routes for CSFLite. Routes are added step by step (design §13)."""

from django.urls import path

from csflite.assessments import views

urlpatterns = [
    path("", views.assessment_list, name="assessment-list"),
    path("healthz", views.healthz, name="healthz"),
    path("login", views.login, name="login"),
    path("logout", views.logout, name="logout"),
    path("assessments/new", views.assessment_new, name="assessment-new"),
    path("assessments/import", views.assessment_import, name="assessment-import"),
    path("assessments/<uuid:assessment_id>/section/<int:n>", views.section, name="section"),
    path("assessments/<uuid:assessment_id>/evidence/<uuid:evidence_id>", views.evidence_download, name="evidence"),
    path(
        "assessments/<uuid:assessment_id>/evidence/<uuid:evidence_id>/delete",
        views.evidence_delete,
        name="evidence-delete",
    ),
    path("assessments/<uuid:assessment_id>/results", views.results, name="results"),
    path("assessments/<uuid:assessment_id>/export/<str:artifact>", views.export, name="export"),
]
