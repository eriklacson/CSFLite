"""Views for CSFLite: the assessment list, `/healthz`, the public-mode login, the Scope screen, the section
screens, which save answers, notes and evidence files, the CSV import, the results screen, which shows the saved Result, and its two CSV exports.
"""

import io
import logging
import tempfile
import time
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.db.models import Count, Q
from django.http import FileResponse, Http404, HttpResponse, HttpResponseNotAllowed, HttpResponseRedirect
from django.middleware.csrf import rotate_token
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.crypto import constant_time_compare
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from csflite.assessments.forms import ANSWERS, EVIDENCE_EXTENSIONS, EvidenceForm, ImportForm, ScopeForm, SectionForm
from csflite.assessments.login import SIGNED_IN
from csflite.assessments.lookup import get_lookup
from csflite.assessments.models import Assessment, Evidence, Response
from csflite.assessments.scoring import Unfinished, check_known, score
from tools import report_helpers
from tools.global_helpers import write_to_csv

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

# level, label, swatch, heatmap cell style. A covered control is `none` (design §16).
SEVERITIES = (
    (
        "high",
        "High — control absent",
        "background:var(--color-accent-800)",
        "background:var(--color-accent-800);color:var(--color-bg);border:1px solid transparent",
    ),
    (
        "medium",
        "Medium — partial coverage",
        "background:var(--color-accent-200)",
        "background:var(--color-accent-200);color:var(--color-accent-900);border:1px solid transparent",
    ),
    ("none", "None — covered", "border:1px solid var(--color-divider)", "border:1px solid var(--color-divider)"),
)


def _sections():
    """One section per CSF Function, in the lookup file's order."""
    sections = []
    for row in get_lookup().rows:
        if not sections or sections[-1]["function"] != row["csf_function"]:
            sections.append({"number": len(sections) + 1, "function": row["csf_function"], "rows": []})
        sections[-1]["rows"].append(row)
    return sections


def _context(stage_label, assessment=None, **extra):
    return {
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


@require_http_methods(["GET", "HEAD", "POST"])
def assessment_import(request):
    """Import a checklist CSV as a completed assessment, or nothing at all (design §14; INV-2, INV-33, F-7)."""
    errors = []
    if request.method == "POST":
        form = ImportForm(request.POST, request.FILES)
        form.is_valid()
        errors = [message for messages in form.errors.values() for message in messages]
        try:
            check_known(form.rows)
        except ValueError as error:  # the file's own IDs: shown to the sender, never logged
            errors.append(str(error))
        if not errors:
            with transaction.atomic():
                assessment = Assessment.objects.create(label=form.cleaned_data["organization"])
                _save(assessment, form.answers(), finishing=True)
            return redirect("results", assessment_id=assessment.id)
    return render(request, "assessments/import.html", _context("Import", errors=errors))


def _progress(assessment):
    """How many of the 25 questions have a saved answer."""
    return assessment.responses.exclude(response=None).count()


@require_http_methods(["GET", "HEAD", "POST"])
def section(request, assessment_id, n):
    """A section screen. Next saves the whole section, or nothing if any answer is blank or wrong (INV-1, F-6).

    Any chosen files are saved first, whichever button was pressed (INV-37, F-8). The Attach button does no more
    than that: it shows the screen again with the typed values, saving no answer. A refused file stops Next.
    """
    assessment = get_object_or_404(Assessment, pk=assessment_id)
    sections = _sections()
    if not 1 <= n <= len(sections):
        raise Http404
    if request.method != "POST":
        return _section_screen(request, assessment, n)

    rows = sections[n - 1]["rows"]
    file_errors = _attach_chosen(request, assessment, rows)
    if "attach" in request.POST:
        sid = request.POST["attach"]
        if f"file-{sid}" not in request.FILES:
            file_errors[sid] = EvidenceForm(0, data={}, files={}).errors["file"][0]
        return _section_screen(request, assessment, n, typed=request.POST, file_errors=file_errors)

    form = SectionForm(rows, request.POST)
    if form.is_valid() and not file_errors:
        _save(assessment, form.answers(), finishing=n == len(sections))
        if n == len(sections):
            return redirect("results", assessment_id=assessment.id)
        return redirect("section", assessment_id=assessment.id, n=n + 1)
    return _section_screen(request, assessment, n, form=form, file_errors=file_errors)


def _attach_chosen(request, assessment, rows):
    """Save each chosen file of this section's questions. Returns {subcategory ID: why a file was refused}."""
    errors = {}
    for row in rows:
        sid = row["csf_subcategory_id"]
        upload = request.FILES.get(f"file-{sid}")
        if upload is None:
            continue
        existing = Evidence.objects.filter(response__assessment=assessment, response__csf_subcategory_id=sid)
        form = EvidenceForm(existing.count(), data={}, files={"file": upload})
        if not form.is_valid():
            errors[sid] = form.errors["file"][0]
            continue
        # A file can come before the answer, so the response may be blank (INV-1: nothing is defaulted).
        response = assessment.responses.filter(csf_subcategory_id=sid).first()
        if response is None:
            response = Response.objects.create(assessment=assessment, csf_subcategory_id=sid)
        Evidence.objects.create(response=response, file=upload, original_filename=upload.name, size_bytes=upload.size)
    return errors


def _section_screen(request, assessment, n, form=None, typed=None, file_errors=None):
    """Render a section screen. `form` is a submitted form with its errors. `typed` holds values to keep on
    screen without checking them. With neither, the saved answers are shown.
    """
    sections = _sections()
    rows = sections[n - 1]["rows"]
    blocked = form is not None and not form.is_valid()
    if form is None:
        ids = [row["csf_subcategory_id"] for row in rows]
        initial = {}
        for r in assessment.responses.filter(csf_subcategory_id__in=ids):
            initial[r.csf_subcategory_id] = r.response
            initial[f"notes-{r.csf_subcategory_id}"] = r.notes
        if typed is not None:
            names = ids + [f"notes-{sid}" for sid in ids]
            initial.update({name: typed[name] for name in names if name in typed})
        form = SectionForm(rows, initial=initial)

    files = {}
    for item in Evidence.objects.filter(response__assessment=assessment).select_related("response"):
        files.setdefault(item.response.csf_subcategory_id, []).append(item)
    questions = [
        {
            "row": row,
            "answer": form[row["csf_subcategory_id"]].value(),
            "notes": form[f"notes-{row['csf_subcategory_id']}"].value() or "",
            "notes_name": f"notes-{row['csf_subcategory_id']}",
            "error": (form.errors.get(row["csf_subcategory_id"]) or [""])[0],
            "notes_error": (form.errors.get(f"notes-{row['csf_subcategory_id']}") or [""])[0],
            "files": files.get(row["csf_subcategory_id"], []),
            "file_name": f"file-{row['csf_subcategory_id']}",
            "file_error": (file_errors or {}).get(row["csf_subcategory_id"], ""),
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
        accept=",".join(f".{ext}" for ext in EVIDENCE_EXTENSIONS),
        blocked=blocked,
        answered=answered,
        percent=round(100 * answered / len(get_lookup().rows)),
        on_screen=sum(1 for q in questions if q["answer"] in ANSWERS),
    )
    return render(request, "assessments/section.html", context)


def _evidence_of(assessment_id, evidence_id):
    """One evidence row, only through the assessment it belongs to (INV-11)."""
    return get_object_or_404(
        Evidence.objects.select_related("response__assessment"), pk=evidence_id, response__assessment_id=assessment_id
    )


@require_safe
def evidence_download(request, assessment_id, evidence_id):
    """Stream one file as an attachment under its original name (INV-11). The app never opens or renders it."""
    evidence = _evidence_of(assessment_id, evidence_id)
    try:
        stored = evidence.file.storage.open(evidence.file.name, "rb")
    except FileNotFoundError:
        raise Http404 from None
    return FileResponse(
        stored, as_attachment=True, filename=evidence.original_filename, content_type="application/octet-stream"
    )


@require_POST
def evidence_delete(request, assessment_id, evidence_id):
    """Remove one file: the row, then the file (INV-13, G-11). The section screen keeps the typed values."""
    evidence = _evidence_of(assessment_id, evidence_id)
    assessment = evidence.response.assessment
    sid = evidence.response.csf_subcategory_id
    evidence.delete()
    for number, group in enumerate(_sections(), start=1):
        if any(row["csf_subcategory_id"] == sid for row in group["rows"]):
            file_errors = _attach_chosen(request, assessment, group["rows"])
            return _section_screen(request, assessment, number, typed=request.POST, file_errors=file_errors)
    return redirect("section", assessment_id=assessment.id, n=1)


@transaction.atomic
def _save(assessment, answers, finishing=False):
    """Write the section's answers and notes, then set the status (INV-33).

    Only a changed answer or note is written. The first saved answer sets `in_progress`. A changed answer or note
    on a completed assessment reopens it and clears `completed_at` (CHK-0017 F-3). `finishing` is Next on the
    last section.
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
    if finishing:
        _complete(assessment)


def _complete(assessment):
    """Score and complete, once per change (INV-33). With a blank left anywhere, nothing happens (G-19, F-11).

    A completed assessment with nothing changed is still `completed` here, so no new Result is written.
    """
    if assessment.status == Assessment.Status.COMPLETED:
        return
    try:
        score(assessment)
    except Unfinished:
        return
    assessment.status = Assessment.Status.COMPLETED
    assessment.completed_at = timezone.now()
    assessment.save(update_fields=["status", "completed_at"])


def _percent(value):
    """A whole percent, halves rounded up, as the prototype shows it."""
    return int(value + 0.5)


def _first_unanswered(assessment):
    """The first section with a blank and the number of blanks. The last section and 0 if there is none."""
    answered = set(assessment.responses.exclude(response=None).values_list("csf_subcategory_id", flat=True))
    sections = _sections()
    blank = [(s["number"], r) for s in sections for r in s["rows"] if r["csf_subcategory_id"] not in answered]
    return (blank[0][0] if blank else len(sections)), len(blank)


def _report(result):
    """The figures for one saved Result. It reads only what was saved, so the screen never re-scores (INV-8)."""
    names = {level: (label, swatch, cell) for level, label, swatch, cell in SEVERITIES}
    total = report_helpers.coverage(result.assessment_json)
    counts = report_helpers.severity_counts(result.heatmap_json)
    return {
        "coverage": _percent(total["percent"]),
        "earned": f"{total['earned']:.2f}",
        "total": f"{total['total']:.2f}",
        "item_count": len(result.assessment_json),
        "severities": [
            {"level": level, "label": label, "swatch": swatch, "count": counts[level]}
            for level, (label, swatch, _) in names.items()
        ],
        "groups": [
            {"name": g["group"], "percent": _percent(g["percent"])}
            for g in report_helpers.coverage_by_group(result.assessment_json)
        ],
        # Already sorted by gap, largest first, then by ID.
        "cells": [{**row, "style": names[row["severity"]][2]} for row in result.heatmap_json],
    }


@require_safe
def results(request, assessment_id):
    """The newest saved Result, or, with none, where to go to finish (INV-33, F-11)."""
    assessment = get_object_or_404(Assessment, pk=assessment_id)
    result = assessment.results.first()
    if result is None:
        section_number, blanks = _first_unanswered(assessment)
        context = _context("Not finished", assessment, section_number=section_number, blanks=blanks)
        return render(request, "assessments/unfinished.html", context)
    context = _context("Complete", assessment, report=_report(result))
    return render(request, "assessments/results.html", context)


# The two export files: the Result field each is written from, and its columns (spec brief §3).
# The order is fixed here because a database may not keep the key order of stored JSON (CO-13).
EXPORTS = {
    "governance_assessment.csv": (
        "assessment_json",
        (
            "csf_subcategory_id",
            "csf_subcategory_name",
            "response",
            "score",
            "weight",
            "recommendation",
            "assessment_score",
            "gap_score",
        ),
    ),
    "governance_heatmap.csv": ("heatmap_json", ("csf_subcategory_id", "name", "response", "severity", "gap_score")),
}


@require_safe
def export(request, assessment_id, artifact):
    """One CSV of the newest saved Result (INV-33), so an export never re-scores (INV-8). 404 with no Result."""
    if artifact not in EXPORTS:
        raise Http404
    result = get_object_or_404(Assessment, pk=assessment_id).results.first()
    if result is None:
        raise Http404
    field, columns = EXPORTS[artifact]
    rows = [{column: row[column] for column in columns} for row in getattr(result, field)]
    # CO-13: write_to_csv() writes to a path, so write a temporary file and send its bytes (design §8, F-10).
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "export.csv"  # a fixed name, so no request text reaches a file path
        write_to_csv(rows, path)
        content = path.read_bytes()
    return FileResponse(
        io.BytesIO(content), as_attachment=True, filename=artifact, content_type="text/csv; charset=utf-8"
    )
