"""The Evidence model and where its files go (plan T-63, T-64; INV-12, INV-21, INV-22; CO-1, CO-20)."""

import re
import uuid
from pathlib import Path

import pytest
from django.core.files.base import ContentFile

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("media_root")]

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _response(label="Example Org"):
    from csflite.assessments.models import Assessment, Response

    a = Assessment.objects.create(label=label)
    return Response.objects.create(assessment=a, csf_subcategory_id="GV.PO-01")


def _attach(response, name="Board minutes.PDF", content=b"minutes"):
    from csflite.assessments.models import Evidence

    return Evidence.objects.create(
        response=response,
        file=ContentFile(content, name=name),
        original_filename=name,
        size_bytes=len(content),
    )


def _files(root):
    return sorted(p for p in Path(root).rglob("*") if p.is_file())


def test_the_key_is_the_assessment_id_and_a_random_name(media_root):
    response = _response()
    evidence = _attach(response)

    assert re.fullmatch(rf"{response.assessment_id}/[0-9a-f]{{32}}\.pdf", evidence.file.name)
    assert (media_root / evidence.file.name).read_bytes() == b"minutes"


def test_the_original_name_is_only_in_the_database(media_root):
    evidence = _attach(_response(), name="Acme board minutes.pdf")

    assert evidence.original_filename == "Acme board minutes.pdf"
    assert not any("Acme" in str(p.relative_to(media_root)) for p in media_root.rglob("*"))


def test_two_files_with_the_same_name_get_two_keys(media_root):
    response = _response()

    assert _attach(response).file.name != _attach(response).file.name
    assert len(_files(media_root)) == 2


def test_the_key_is_a_uuid_and_the_time_is_utc():
    evidence = _attach(_response())

    assert isinstance(evidence.pk, uuid.UUID)
    assert evidence.uploaded_at.utcoffset().total_seconds() == 0


def test_deleting_the_response_deletes_rows_and_files(media_root, django_capture_on_commit_callbacks):
    from csflite.assessments.models import Evidence

    response = _response()
    _attach(response)
    with django_capture_on_commit_callbacks(execute=True):
        response.delete()

    assert Evidence.objects.count() == 0
    assert _files(media_root) == []


def test_deleting_the_assessment_deletes_its_files_and_no_others(media_root, django_capture_on_commit_callbacks):
    mine, other = _response("One"), _response("Two")
    _attach(mine)
    kept = _attach(other)
    with django_capture_on_commit_callbacks(execute=True):
        mine.assessment.delete()

    assert _files(media_root) == [media_root / kept.file.name]


def test_the_file_is_deleted_only_after_the_row_is_committed(media_root, django_capture_on_commit_callbacks):
    evidence = _attach(_response())
    path = media_root / evidence.file.name
    with django_capture_on_commit_callbacks() as callbacks:
        evidence.delete()
        assert path.exists()
    for callback in callbacks:
        callback()

    assert not path.exists()


def test_the_media_root_defaults_to_data_evidence(load_settings):
    assert load_settings()["CSFLITE_MEDIA_ROOT"] == "/data/evidence"
    assert load_settings()["MEDIA_ROOT"] == "/data/evidence"


def test_the_operator_can_move_the_media_root(load_settings):
    assert load_settings(CSFLITE_MEDIA_ROOT="/data/files")["MEDIA_ROOT"] == "/data/files"


def test_compose_passes_the_media_root():
    text = (PROJECT_ROOT / "docker-compose.yml").read_text(encoding="utf-8")

    assert "CSFLITE_MEDIA_ROOT: ${CSFLITE_MEDIA_ROOT:-}" in text
