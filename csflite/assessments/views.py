"""Views for CSFLite: the placeholder page, `/healthz` and the public-mode login (plan phase4-web-interface)."""

import logging
import time
from datetime import timedelta

from django.conf import settings
from django.core.cache import cache
from django.http import Http404, HttpResponse, HttpResponseNotAllowed, HttpResponseRedirect
from django.middleware.csrf import rotate_token
from django.shortcuts import render
from django.utils import timezone
from django.utils.crypto import constant_time_compare
from django.views.decorators.http import require_safe

from csflite.assessments.login import SIGNED_IN

logger = logging.getLogger("csflite.login")

# standards §6: at most 10 wrong passwords per minute, counted across the whole app.
LOGIN_LIMIT = 10
LOGIN_ERROR = "Wrong password."


@require_safe
def placeholder(request):
    return render(request, "assessments/placeholder.html")


@require_safe
def healthz(request):
    """Liveness only. It does not touch the database, so a slow database cannot restart the container (G-10)."""
    return HttpResponse("ok", content_type="text/plain; charset=utf-8")


def _public_only():
    """`/login` and `/logout` exist in public mode only. In local mode they are a 404."""
    if not settings.CSFLITE_PUBLIC:
        raise Http404


def _failures_key():
    """One counter per clock minute. The limit ends when the minute ends."""
    return f"csflite:login-failures:{int(time.time() // 60)}"


def login(request):
    _public_only()
    if request.method in ("GET", "HEAD"):
        return render(request, "assessments/login.html")
    if request.method != "POST":
        return HttpResponseNotAllowed(["GET", "HEAD", "POST"])

    key = _failures_key()
    if cache.get(key, 0) >= LOGIN_LIMIT:
        # The password is not checked once the limit is reached (standards §6).
        return HttpResponse(
            "Too many wrong passwords. Try again in a minute.", status=429, content_type="text/plain; charset=utf-8"
        )

    typed = request.POST.get("password", "")
    if constant_time_compare(typed, settings.CSFLITE_PASSWORD):
        # INV-31: a new session ID on sign-in. INV-32: the session ends 12 hours from now, whatever happens.
        request.session.cycle_key()
        request.session[SIGNED_IN] = True
        request.session.set_expiry(timezone.now() + timedelta(seconds=settings.SESSION_COOKIE_AGE))
        rotate_token(request)
        return HttpResponseRedirect("/")

    cache.add(key, 0, timeout=120)
    cache.incr(key)
    # F-12: log the failure, never the typed value (INV-18, standards §4).
    logger.warning("login failed")
    return render(request, "assessments/login.html", {"error": LOGIN_ERROR})


def logout(request):
    """POST only, CSRF-protected by the middleware, public mode only (design §13, ADR-0013)."""
    _public_only()
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    request.session.flush()
    return HttpResponseRedirect("/login")
