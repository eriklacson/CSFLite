"""Public-mode sign-in: the session flag and the middleware that guards every page (INV-17, design §10).

Local mode has no login. This module does nothing unless `CSFLITE_PUBLIC` is true.
"""

from django.conf import settings
from django.http import HttpResponseRedirect

SIGNED_IN = "csflite_signed_in"

# The only routes a request without a session may reach (INV-17, G-10). `/static/` is exempt too
# (CHK-0013 F-1), but WhiteNoise answers it before this middleware runs, so it is not listed here.
EXEMPT_PATHS = {"/login", "/healthz"}


def is_signed_in(request):
    return bool(request.session.get(SIGNED_IN))


class PublicModeLoginMiddleware:
    """In public mode, send every request without a signed-in session to `/login`.

    It runs before URL routing, so an unknown path also goes to `/login` and reveals nothing.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if settings.CSFLITE_PUBLIC and request.path_info not in EXEMPT_PATHS and not is_signed_in(request):
            return HttpResponseRedirect("/login")
        return self.get_response(request)
