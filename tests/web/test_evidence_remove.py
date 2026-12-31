"""Removing evidence (plan T-63, T-67; INV-13, INV-17, INV-19, INV-22, INV-37; G-11; standards §4).

CSFLITE_PUBLIC is turned on for the no-session test.
"""

import logging
import re
import secrets
from pathlib import Path
from unittest import mock

import pytest
from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage
from django.test import Client

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("media_root")]

HTTPS = {"HTTP_X_FORWARDED_PROTO": "https", "HTTP_HOST": "testserver"}
SID = "GV.PO-01"


def _models():
    from csflite.assessments.models import Assessment, Evidence, Response

    return Assessment, Evidence, Response


def _evidence(name="policy.pdf", **fields):
    Assessment, Evidence, Response = _models()
    a = Assessment.objects.create(label="Example Org", **fields)
    response = Response.objects.create(assessment=a, csf_subcategory_id=SID)
    return Evidence.objects.create(
        response=response, file=ContentFile(b"data", name=name), original_filename=name, size_bytes=4
    )


def _url(e, assessment_id=None):
    return f"/assessments/{assessment_id or e.response.assessment_id}/evidence/{e.id}/delete"


def _files(root):
    return [p for p in Path(root).rglob("*") if p.is_file()]


@pytest.mark.usefixtures("local_mode")
def test_a_post_deletes_the_row_and_the_file(client, media_root, django_capture_on_commit_callbacks):
    e = _evidence()
    with django_capture_on_commit_callbacks(execute=True):
        r = client.post(_url(e))

    assert r.status_code == 200
    assert _models()[1].objects.count() == 0
    assert _files(media_root) == []
    assert f"/evidence/{e.id}" not in r.content.decode()


@pytest.mark.usefixtures("local_mode")
def test_a_get_removes_nothing(client, media_root):
    e = _evidence()

    assert client.get(_url(e)).status_code == 405
    assert _models()[1].objects.count() == 1
    assert len(_files(media_root)) == 1


@pytest.mark.usefixtures("local_mode")
def test_remove_needs_the_csrf_token(media_root):
    e = _evidence()

    assert Client(enforce_csrf_checks=True).post(_url(e)).status_code == 403
    assert _models()[1].objects.count() == 1


@pytest.mark.usefixtures("local_mode")
def test_evidence_of_another_assessment_is_not_removed(client):
    mine, other = _evidence(), _evidence()

    assert client.post(_url(other, assessment_id=mine.response.assessment_id)).status_code == 404
    assert _models()[1].objects.count() == 2


@pytest.mark.usefixtures("local_mode")
def test_remove_keeps_typed_values_and_changes_no_answer_or_status(client):
    e = _evidence(status="completed")
    r = client.post(_url(e), {SID: "No", f"notes-{SID}": "typed, not saved"})
    body = r.content.decode()

    assert re.search(rf'name="{re.escape(SID)}" value="No" checked', body)
    assert "typed, not saved" in body
    response = _models()[2].objects.get()
    assert (response.response, response.notes) == (None, "")
    assert response.assessment.status == "completed"


@pytest.mark.usefixtures("local_mode")
def test_each_listed_file_has_a_remove_button(client):
    e = _evidence()
    body = client.get(f"/assessments/{e.response.assessment_id}/section/1").content.decode()

    assert re.search(rf'<button[^>]*formaction="{re.escape(_url(e))}"', body)


def test_a_failed_file_delete_still_removes_the_row_and_logs_no_file_name(
    client, local_mode, media_root, caplog, django_capture_on_commit_callbacks
):
    canary = f"canary-{secrets.token_hex(8)}"
    e = _evidence(name=f"{canary}.pdf")
    with mock.patch.object(FileSystemStorage, "delete", side_effect=OSError("disk says no")):
        with caplog.at_level(logging.DEBUG), django_capture_on_commit_callbacks(execute=True):
            r = client.post(_url(e))

    assert r.status_code == 200
    assert _models()[1].objects.count() == 0
    assert len(_files(media_root)) == 1
    assert any(record.levelno >= logging.ERROR and str(e.id) in record.getMessage() for record in caplog.records)
    assert canary not in caplog.text


@pytest.mark.usefixtures("public_mode")
def test_remove_with_no_session_in_public_mode_goes_to_login(client, settings, media_root):
    assert settings.CSFLITE_PUBLIC
    e = _evidence()
    r = client.post(_url(e), **HTTPS)

    assert (r.status_code, r["Location"]) == (302, "/login")
    assert _models()[1].objects.count() == 1
    assert len(_files(media_root)) == 1
