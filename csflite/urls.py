"""URL routes for CSFLite. Routes are added step by step (design §13)."""

from django.urls import path

from csflite.assessments import views

urlpatterns = [
    path("", views.placeholder, name="placeholder"),
    path("healthz", views.healthz, name="healthz"),
    path("login", views.login, name="login"),
    path("logout", views.logout, name="logout"),
]
