"""Views for CSFLite: the assessment list, `/healthz`, the public-mode login, the Scope screen, the section
screens, which save answers and notes, and the results screen (still mocked, plan "The mock pieces")."""

import logging
import time
from datetime import timedelta

from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.db.models import Count, Q
from django.http import Http404, HttpResponse, HttpResponseNotAllowed, HttpResponseRedirect
from django.middleware.csrf import rotate_token
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.crypto import constant_time_compare
from django.views.decorators.http import require_http_methods, require_safe

from csflite.assessments import mock
from csflite.assessments.forms import ANSWERS, ScopeForm, SectionForm
from csflite.assessments.login import SIGNED_IN
from csflite.assessments.lookup import get_lookup
from csflite.assessments.models import Assessment, Response

logger = logging.getLogger("csflite.login")

# standards §6: at most 10 wrong passwords per minute, counted across the whole app.
LOGIN_LIMIT = 10
LOGIN_ERROR = "Wrong password."


@require_safe
def assessment_list(request):
    """Every assessment, newest first, with no pagination (standards §6, G-22)."""
    # Django drops Meta.ordering from a grouped query, so the newest-first order is set again here.
    answered = Count("responses", filter=Q(responses__response__isnull=False))
    assessments = Assessment.objects.annotate(answered=answered).order_by(*Assessment._meta.ordering)
    context = {"assessments": assessments, "question_count": len(get_lookup().rows)}
    return render(request, "assessments/list.html", context)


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


# --- The questionnaire screens. Questions come from csf_lookup.csv (CO-7) --------------------------------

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


def _progress(assessment):
    """How many of the 25 questions have a saved answer."""
    return assessment.responses.exclude(response=None).count()


@require_http_methods(["GET", "HEAD", "POST"])
def section(request, assessment_id, n):
    """A section screen. Next saves the whole section, or nothing if any answer is blank or wrong (INV-1, F-6)."""
    assessment = get_object_or_404(Assessment, pk=assessment_id)
    sections = _sections()
    if not 1 <= n <= len(sections):
        raise Http404
    rows = sections[n - 1]["rows"]

    if request.method == "POST":
        form = SectionForm(rows, request.POST)
        if form.is_valid():
            _save(assessment, form.answers())
            if n == len(sections):
                return redirect("results", assessment_id=assessment.id)
            return redirect("section", assessment_id=assessment.id, n=n + 1)
    else:
        ids = [row["csf_subcategory_id"] for row in rows]
        initial = {}
        for r in assessment.responses.filter(csf_subcategory_id__in=ids):
            initial[r.csf_subcategory_id] = r.response
            initial[f"notes-{r.csf_subcategory_id}"] = r.notes
        form = SectionForm(rows, initial=initial)

    questions = [
        {
            "row": row,
            "answer": form[row["csf_subcategory_id"]].value(),
            "notes": form[f"notes-{row['csf_subcategory_id']}"].value() or "",
            "notes_name": f"notes-{row['csf_subcategory_id']}",
            "error": (form.errors.get(row["csf_subcategory_id"]) or [""])[0],
            "notes_error": (form.errors.get(f"notes-{row['csf_subcategory_id']}") or [""])[0],
        }
        for row in rows
    ]
    answered = _progress(assessment)
    context = _context(
        f"Screen {n} of {len(sections)}",
        assessment,
        section=sections[n - 1],
        questions=questions,
        options=ANSWERS,
        blocked=form.is_bound,
        answered=answered,
        percent=round(100 * answered / len(get_lookup().rows)),
        on_screen=sum(1 for q in questions if q["answer"] in ANSWERS),
    )
    return render(request, "assessments/section.html", context)


@transaction.atomic
def _save(assessment, answers):
    """Write the section's answers and notes, then set the status (INV-33).

    Only a changed answer or note is written. The first saved answer sets `in_progress`. A changed answer or note
    on a completed assessment reopens it and clears `completed_at` (CHK-0017 F-3). Completion and its Result are
    written in step 7.
    """
    saved = {r.csf_subcategory_id: r for r in assessment.responses.filter(csf_subcategory_id__in=list(answers))}
    changed = False
    for sid, (response, notes) in answers.items():
        r = saved.get(sid) or Response(assessment=assessment, csf_subcategory_id=sid)
        if r._state.adding or (r.response, r.notes) != (response, notes):
            r.response = response
            r.notes = notes
            r.save()
            changed = True
    if changed and assessment.status != Assessment.Status.IN_PROGRESS:
        assessment.status = Assessment.Status.IN_PROGRESS
        assessment.completed_at = None
        assessment.save(update_fields=["status", "completed_at"])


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
