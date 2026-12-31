"""Downloading evidence through the app, and only through the app (plan T-63, T-66; INV-11, INV-17; SC-5).

CSFLITE_PUBLIC is turned on for the no-session test.
"""

import uuid

import pytest
from django.core.files.base import ContentFile

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("media_root")]

HTTPS = {"HTTP_X_FORWARDED_PROTO": "https", "HTTP_HOST": "testserver"}


def _evidence(name="policy.pdf", content=b"secret policy"):
    from csflite.assessments.models import Assessment, Evidence, Response

    a = Assessment.objects.create(label="Example Org")
    response = Response.objects.create(assessment=a, csf_subcategory_id="GV.PO-01")
    return Evidence.objects.create(
        response=response, file=ContentFile(content, name=name), original_filename=name, size_bytes=len(content)
    )


def _url(e, assessment_id=None):
    return f"/assessments/{assessment_id or e.response.assessment_id}/evidence/{e.id}"


def _body(response):
    return b"".join(response.streaming_content)


@pytest.mark.usefixtures("local_mode")
def test_it_streams_as_an_attachment_under_the_original_name(client):
    r = client.get(_url(_evidence()))

    assert r.status_code == 200
    assert r.streaming
    assert r["Content-Disposition"] == 'attachment; filename="policy.pdf"'
    assert r["Content-Type"] == "application/octet-stream"
    assert r["X-Content-Type-Options"] == "nosniff"
    assert _body(r) == b"secret policy"


@pytest.mark.usefixtures("local_mode")
def test_an_awkward_name_is_encoded_safely(client):
    r = client.get(_url(_evidence(name='Ünïcode "quoted";\r\nname.pdf')))
    header = r["Content-Disposition"]

    assert header.startswith("attachment;")
    assert "\r" not in header
    assert "\n" not in header
    assert "filename*=utf-8''" in header


@pytest.mark.usefixtures("local_mode")
def test_evidence_of_another_assessment_is_not_found(client):
    mine, other = _evidence(), _evidence()

    assert client.get(_url(other, assessment_id=mine.response.assessment_id)).status_code == 404


@pytest.mark.usefixtures("local_mode")
def test_unknown_evidence_is_not_found(client):
    e = _evidence()

    assert client.get(f"/assessments/{e.response.assessment_id}/evidence/{uuid.uuid4()}").status_code == 404


@pytest.mark.usefixtures("local_mode")
def test_a_missing_file_is_not_found(client, media_root):
    e = _evidence()
    (media_root / e.file.name).unlink()

    assert client.get(_url(e)).status_code == 404


@pytest.mark.usefixtures("local_mode")
@pytest.mark.parametrize("prefix", ["/", "/media/", "/static/", "/evidence/", "/data/evidence/"])
def test_the_stored_file_has_no_public_url(client, prefix):
    e = _evidence()

    assert client.get(prefix + e.file.name).status_code == 404


@pytest.mark.usefixtures("local_mode")
def test_download_does_not_take_a_post(client):
    assert client.post(_url(_evidence())).status_code == 405


@pytest.mark.usefixtures("public_mode")
def test_download_with_no_session_in_public_mode_goes_to_login(client, settings):
    assert settings.CSFLITE_PUBLIC
    r = client.get(_url(_evidence()), **HTTPS)

    assert (r.status_code, r["Location"]) == (302, "/login")
