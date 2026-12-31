"""Fixes from the Step 9 review (CHK-0021 F-1, F-2): the upload form (CO-5) and no tenancy fields (INV-34)."""

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile


def _errors(upload=None, existing=0):
    from csflite.assessments.forms import EvidenceForm

    form = EvidenceForm(existing, data={}, files={"file": upload} if upload else {})
    return list(form.errors.get("file", []))


def test_the_upload_form_accepts_an_allowed_file():
    assert _errors(SimpleUploadedFile("policy.pdf", b"x")) == []


@pytest.mark.parametrize(
    ("upload", "existing", "message"),
    [
        (None, 0, "Choose a file first."),
        (("policy.pdf", b""), 0, "The file is empty."),
        (("page.html", b"x"), 0, "This file type is not allowed."),
        (("policy.pdf", b"x"), 10, "This question already has 10 files."),
    ],
)
def test_the_upload_form_refuses(upload, existing, message):
    upload = SimpleUploadedFile(*upload) if upload else None
    errors = _errors(upload, existing)

    assert len(errors) == 1
    assert errors[0].startswith(message)


def test_evidence_has_no_tenancy_fields():
    """INV-34."""
    from csflite.assessments.models import Evidence

    names = {f.name for f in Evidence._meta.get_fields()}

    assert not any("organization" in n or "tenant" in n for n in names)
