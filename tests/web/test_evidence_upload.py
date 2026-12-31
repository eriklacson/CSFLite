"""Attaching evidence on the section screens (plan T-63, T-65; INV-3, INV-6, INV-17, INV-37; F-8; standards §4, §6).

The file for a question is posted as `file-<subcategory ID>`. Its Attach button posts `attach=<subcategory ID>`.
CSFLITE_PUBLIC is turned on for the no-session tests.
"""

import logging
import re
import secrets
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("media_root")]

HTTPS = {"HTTP_X_FORWARDED_PROTO": "https", "HTTP_HOST": "testserver"}
MB25 = 26_214_400
SID = "GV.PO-01"


def _models():
    from csflite.assessments.models import Assessment, Evidence, Response

    return Assessment, Evidence, Response


def _create(label="Example Org", **fields):
    return _models()[0].objects.create(label=label, **fields)


def _url(a, n=1):
    return f"/assessments/{a.id}/section/{n}"


def _section_ids():
    from csflite.assessments.lookup import get_lookup

    rows = get_lookup().rows
    return [r["csf_subcategory_id"] for r in rows if r["csf_function"] == rows[0]["csf_function"]]


def _file(name="policy.pdf", content=b"data"):
    return SimpleUploadedFile(name, content)


def _attach(client, a, upload, sid=SID, **data):
    return client.post(_url(a), {"attach": sid, f"file-{sid}": upload, **data})


def _files(root):
    return [p for p in Path(root).rglob("*") if p.is_file()]


@pytest.mark.usefixtures("local_mode")
def test_the_form_takes_files_and_each_question_has_an_attach_button(client):
    body = client.get(_url(_create())).content.decode()

    assert 'enctype="multipart/form-data"' in body
    for sid in _section_ids():
        assert f'name="file-{sid}"' in body
        assert re.search(rf'<button[^>]*name="attach"[^>]*value="{re.escape(sid)}"', body)


@pytest.mark.usefixtures("local_mode")
def test_enter_presses_next_and_not_attach(client):
    """The first submit button in the form is the one Enter presses."""
    body = client.get(_url(_create())).content.decode()
    form = body[body.index('enctype="multipart/form-data"') :]
    first = re.search(r'<button[^>]*type="submit"[^>]*>', form).group(0)

    assert "name=" not in first


@pytest.mark.usefixtures("local_mode")
@pytest.mark.parametrize("ext", ["pdf", "png", "jpg", "jpeg", "docx", "xlsx", "pptx", "csv", "txt", "PDF"])
def test_an_allowed_file_is_saved_and_listed(client, media_root, ext):
    a = _create()
    r = _attach(client, a, _file(f"policy.{ext}"))

    assert r.status_code == 200
    evidence = _models()[1].objects.get()
    assert (evidence.original_filename, evidence.size_bytes) == (f"policy.{ext}", 4)
    assert evidence.response.csf_subcategory_id == SID
    assert len(_files(media_root)) == 1
    body = r.content.decode()
    assert f"policy.{ext}" in body
    assert f'href="/assessments/{a.id}/evidence/{evidence.id}"' in body


@pytest.mark.usefixtures("local_mode")
@pytest.mark.parametrize("name", ["page.html", "image.svg", "bundle.zip", "run.exe", "noextension", "a.pdf.html"])
def test_another_extension_is_refused(client, media_root, name):
    r = _attach(client, _create(), _file(name))

    assert r.status_code == 200
    assert "This file type is not allowed." in r.content.decode()
    assert _models()[1].objects.count() == 0
    assert _files(media_root) == []


@pytest.mark.usefixtures("local_mode")
def test_a_file_of_exactly_25_mb_is_accepted(client):
    _attach(client, _create(), _file(content=b"x" * MB25))

    assert _models()[1].objects.get().size_bytes == MB25


@pytest.mark.usefixtures("local_mode")
def test_a_file_over_25_mb_is_refused(client, media_root):
    r = _attach(client, _create(), _file(content=b"x" * (MB25 + 1)))

    assert "The file is larger than 25 MB." in r.content.decode()
    assert _files(media_root) == []


@pytest.mark.usefixtures("local_mode")
def test_an_empty_file_is_refused(client):
    r = _attach(client, _create(), _file(content=b""))

    assert "The file is empty." in r.content.decode()
    assert _models()[1].objects.count() == 0


@pytest.mark.usefixtures("local_mode")
def test_attach_with_no_file_says_so(client):
    r = client.post(_url(_create()), {"attach": SID})

    assert "Choose a file first." in r.content.decode()


@pytest.mark.usefixtures("local_mode")
def test_a_question_holds_at_most_10_files(client, media_root):
    a = _create()
    for i in range(10):
        _attach(client, a, _file(f"f{i}.txt"))
    r = _attach(client, a, _file("f10.txt"))

    assert "This question already has 10 files." in r.content.decode()
    assert _models()[1].objects.count() == 10
    assert len(_files(media_root)) == 10


@pytest.mark.usefixtures("local_mode")
def test_attach_keeps_typed_values_but_does_not_save_them(client):
    a = _create()
    r = _attach(client, a, _file(), **{SID: "Partial", f"notes-{SID}": "typed, not saved"})
    body = r.content.decode()

    assert re.search(rf'name="{re.escape(SID)}" value="Partial" checked', body)
    assert "typed, not saved" in body
    response = _models()[2].objects.get()
    assert (response.response, response.notes) == (None, "")
    a.refresh_from_db()
    assert a.status == "draft"
    assert "Answer this question." not in body


@pytest.mark.usefixtures("local_mode")
def test_a_refused_file_keeps_the_typed_answers(client):
    r = _attach(client, _create(), _file("page.html"), **{SID: "No", f"notes-{SID}": "keep me"})
    body = r.content.decode()

    assert re.search(rf'name="{re.escape(SID)}" value="No" checked', body)
    assert "keep me" in body


@pytest.mark.usefixtures("local_mode")
def test_attaching_does_not_reopen_a_completed_assessment(client):
    a = _create(status="completed")
    _attach(client, a, _file())

    a.refresh_from_db()
    assert a.status == "completed"


@pytest.mark.usefixtures("local_mode")
def test_next_saves_answers_and_any_chosen_file(client):
    a = _create()
    data = {sid: "Yes" for sid in _section_ids()}
    r = client.post(_url(a), {**data, f"file-{SID}": _file()})

    assert (r.status_code, r["Location"]) == (302, _url(a, 2))
    assert _models()[1].objects.count() == 1
    assert _models()[2].objects.filter(response="Yes").count() == len(data)


@pytest.mark.usefixtures("local_mode")
def test_a_blank_question_on_next_still_keeps_the_chosen_file(client):
    a = _create()
    r = client.post(_url(a), {f"file-{SID}": _file()})

    assert r.status_code == 200
    assert "Answer this question." in r.content.decode()
    assert _models()[1].objects.count() == 1
    assert _models()[2].objects.exclude(response=None).count() == 0


@pytest.mark.usefixtures("local_mode")
def test_a_refused_file_on_next_saves_no_answers(client):
    a = _create()
    data = {sid: "Yes" for sid in _section_ids()}
    r = client.post(_url(a), {**data, f"file-{SID}": _file("page.html")})

    assert r.status_code == 200
    assert "This file type is not allowed." in r.content.decode()
    assert _models()[2].objects.count() == 0


@pytest.mark.usefixtures("local_mode")
def test_a_file_for_another_sections_question_is_ignored(client):
    a = _create()
    client.post(_url(a), {"attach": "RC.RP-01", "file-RC.RP-01": _file()})

    assert _models()[1].objects.count() == 0


def test_a_canary_file_name_never_reaches_the_logs(client, local_mode, caplog):
    canary = f"canary-{secrets.token_hex(8)}"
    a = _create()
    with caplog.at_level(logging.DEBUG):
        _attach(client, a, _file(f"{canary}.pdf"))
        _attach(client, a, _file(f"{canary}.html"))
        client.post(_url(a), {f"file-{SID}": _file(f"{canary}.txt")})

    assert canary not in caplog.text


@pytest.mark.usefixtures("public_mode")
def test_upload_with_no_session_in_public_mode_goes_to_login(client, settings, media_root):
    assert settings.CSFLITE_PUBLIC
    a = _create()
    r = client.post(_url(a), {"attach": SID, f"file-{SID}": _file()}, **HTTPS)

    assert (r.status_code, r["Location"]) == (302, "/login")
    assert _models()[1].objects.count() == 0
    assert _files(media_root) == []
