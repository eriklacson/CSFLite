"""Views for CSFLite: the assessment list, `/healthz`, the public-mode login, the Scope screen and the
section and results screens (the last two still partly mocked, plan "The mock pieces")."""

import logging
import time
from datetime import timedelta

from django.conf import settings
from django.core.cache import cache
from django.http import Http404, HttpResponse, HttpResponseNotAllowed, HttpResponseRedirect
from django.middleware.csrf import rotate_token
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.crypto import constant_time_compare
from django.views.decorators.http import require_http_methods, require_safe

from csflite.assessments import mock
from csflite.assessments.forms import ScopeForm
from csflite.assessments.login import SIGNED_IN
from csflite.assessments.lookup import get_lookup
from csflite.assessments.models import Assessment

logger = logging.getLogger("csflite.login")

# standards §6: at most 10 wrong passwords per minute, counted across the whole app.
LOGIN_LIMIT = 10
LOGIN_ERROR = "Wrong password."


@require_safe
def assessment_list(request):
    """Every assessment, newest first, with no pagination (standards §6, G-22)."""
    return render(request, "assessments/list.html", {"assessments": Assessment.objects.all()})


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


# --- Step 4 mock screens (plan "The mock pieces"). Questions come from csf_lookup.csv (CO-7) ---------

OPTIONS = ("Yes", "Partial", "No")
SEVERITIES = (
    ("High — control absent", "background:var(--color-accent-800)"),
    ("Medium — partial coverage", "background:var(--color-accent-200)"),
    ("Low — covered", "border:1px solid var(--color-divider)"),
)


def _sections():
    """One section per CSF Function, in the lookup file's order."""
    sections = []
    for row in get_lookup().rows:
        if not sections or sections[-1]["function"] != row["csf_function"]:
            sections.append({"number": len(sections) + 1, "function": row["csf_function"], "rows": []})
        sections[-1]["rows"].append(row)
    return sections


def _context(stage_label, assessment=None, mocked=False, **extra):
    return {
        "mock": mocked,
        "org_label": assessment.label if assessment else "",
        "assessment_id": assessment.id if assessment else None,
        "stage_label": stage_label,
        "sections": _sections(),
        "question_count": len(get_lookup().rows),
        **extra,
    }


@require_http_methods(["GET", "HEAD", "POST"])
def assessment_new(request):
    """The Scope screen. A valid name creates a draft assessment (INV-33). The form checks it (INV-35)."""
    if request.method == "POST":
        form = ScopeForm(request.POST)
        if form.is_valid():
            assessment = Assessment.objects.create(label=form.cleaned_data["organization"])
            return redirect("section", assessment_id=assessment.id, n=1)
        error = form.errors["organization"][0]
        return render(request, "assessments/scope.html", _context("New assessment", error=error))
    return render(request, "assessments/scope.html", _context("New assessment"))


@require_safe
def section(request, assessment_id, n):
    assessment = get_object_or_404(Assessment, pk=assessment_id)
    sections = _sections()
    if not 1 <= n <= len(sections):
        raise Http404
    context = _context(
        f"Screen {n} of {len(sections)}",
        assessment,
        mocked=True,
        section=sections[n - 1],
        options=OPTIONS,
        inert=mock.MOCK_FORMS,
    )
    return render(request, "assessments/section.html", context)


@require_safe
def results(request, assessment_id):
    assessment = get_object_or_404(Assessment, pk=assessment_id)
    context = _context(
        "Complete",
        assessment,
        mocked=True,
        placeholder=mock.MOCK_RESULTS,
        exports_disabled=mock.MOCK_EXPORTS,
        severities=SEVERITIES,
        rows=get_lookup().rows,
    )
    return render(request, "assessments/results.html", context)
