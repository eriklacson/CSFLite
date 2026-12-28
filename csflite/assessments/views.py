"""Views for CSFLite. Step 2 of plan phase4-web-interface: the placeholder page and `/healthz`."""

from django.http import HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_safe


@require_safe
def placeholder(request):
    return render(request, "assessments/placeholder.html")


@require_safe
def healthz(request):
    """Liveness only. It does not touch the database, so a slow database cannot restart the container (G-10)."""
    return HttpResponse("ok", content_type="text/plain; charset=utf-8")
