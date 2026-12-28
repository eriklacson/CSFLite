"""Template context for every page."""

from django.conf import settings

from csflite.assessments.login import is_signed_in


def login(request):
    """`signed_in` is true only in public mode with a signed-in session. Local mode never reads the session."""
    return {"signed_in": settings.CSFLITE_PUBLIC and is_signed_in(request)}
