"""The Response model (plan T-44, T-45; INV-4, INV-21, INV-22, INV-34; schema M-3).

Each test imports the model inside the test, so the file is collected before the model exists.
"""

import uuid

import pytest

pytestmark = pytest.mark.django_db


def _models():
    from csflite.assessments.models import Assessment, Response

    return Assessment, Response


def _ids():
    from csflite.assessments.lookup import get_lookup

    return [row["csf_subcategory_id"] for row in get_lookup().rows]


def _assessment():
    Assessment, _ = _models()
    return Assessment.objects.create(label="Example Org")


def test_primary_key_is_a_uuid():
    """INV-21."""
    _, Response = _models()
    r = Response.objects.create(assessment=_assessment(), csf_subcategory_id=_ids()[0], response="Yes")

    assert isinstance(r.pk, uuid.UUID)
    assert Response._meta.pk.name == "id"


def test_fields_match_schema_m3():
    """schema M-3: id, assessment, csf_subcategory_id, response, notes, updated_at. Nothing else."""
    _, Response = _models()
    names = {f.name for f in Response._meta.get_fields() if f.concrete}

    assert names == {"id", "assessment", "csf_subcategory_id", "response", "notes", "updated_at"}


def test_no_tenancy_fields():
    """INV-34 (G-1): no organization or tenant column in Phase 4."""
    _, Response = _models()
    names = {f.name for f in Response._meta.get_fields()}

    assert not any("organization" in n or "tenant" in n for n in names)


def test_response_allows_only_yes_partial_no():
    """INV-1: exactly Yes, Partial or No."""
    _, Response = _models()
    field = Response._meta.get_field("response")

    assert [value for value, _ in field.choices] == ["Yes", "Partial", "No"]


def test_an_unanswered_response_is_empty_not_defaulted():
    """schema M-3: empty until answered. INV-1: never defaulted."""
    _, Response = _models()
    r = Response.objects.create(assessment=_assessment(), csf_subcategory_id=_ids()[0])
    r.refresh_from_db()

    assert r.response is None
    assert r.notes == ""


@pytest.mark.parametrize("value", ["yes", "YES", "Maybe", "N/A", " Yes"])
def test_a_wrong_response_value_is_rejected(value):
    """INV-1: case-sensitive, no synonyms."""
    from django.core.exceptions import ValidationError

    _, Response = _models()

    with pytest.raises(ValidationError):
        Response.objects.create(assessment=_assessment(), csf_subcategory_id=_ids()[0], response=value)
    assert Response.objects.count() == 0


def test_the_database_refuses_a_wrong_response_value():
    """INV-1, held by the database too, for writes that skip the model's checks."""
    from django.db import IntegrityError, transaction

    _, Response = _models()
    r = Response.objects.create(assessment=_assessment(), csf_subcategory_id=_ids()[0], response="Yes")

    with pytest.raises(IntegrityError), transaction.atomic():
        Response.objects.filter(pk=r.pk).update(response="yes")


@pytest.mark.parametrize("sid", ["XX.XX-99", "gv.oc-01", "", "GV.OC-1"])
def test_an_unknown_subcategory_is_rejected(sid):
    """INV-4: the ID is checked against csf_lookup.csv by the application."""
    from django.core.exceptions import ValidationError

    _, Response = _models()

    with pytest.raises(ValidationError):
        Response.objects.create(assessment=_assessment(), csf_subcategory_id=sid, response="Yes")
    assert Response.objects.count() == 0


def test_every_lookup_subcategory_is_accepted():
    _, Response = _models()
    a = _assessment()
    for sid in _ids():
        Response.objects.create(assessment=a, csf_subcategory_id=sid, response="No")

    assert a.responses.count() == 25


def test_one_response_per_subcategory_per_assessment():
    """schema M-3: unique on (assessment_id, csf_subcategory_id)."""
    from django.core.exceptions import ValidationError
    from django.db import IntegrityError, transaction

    _, Response = _models()
    a = _assessment()
    sid = _ids()[0]
    Response.objects.create(assessment=a, csf_subcategory_id=sid, response="Yes")

    with pytest.raises((IntegrityError, ValidationError)), transaction.atomic():
        Response.objects.create(assessment=a, csf_subcategory_id=sid, response="No")
    assert Response.objects.count() == 1


def test_the_same_subcategory_in_two_assessments_is_allowed():
    _, Response = _models()
    sid = _ids()[0]
    Response.objects.create(assessment=_assessment(), csf_subcategory_id=sid, response="Yes")
    Response.objects.create(assessment=_assessment(), csf_subcategory_id=sid, response="No")

    assert Response.objects.count() == 2


def test_deleting_an_assessment_deletes_its_responses():
    """INV-22."""
    _, Response = _models()
    a = _assessment()
    other = _assessment()
    Response.objects.create(assessment=a, csf_subcategory_id=_ids()[0], response="Yes")
    Response.objects.create(assessment=a, csf_subcategory_id=_ids()[1], response="No")
    kept = Response.objects.create(assessment=other, csf_subcategory_id=_ids()[0], response="Partial")

    a.delete()

    assert list(Response.objects.all()) == [kept]


def test_notes_are_kept():
    _, Response = _models()
    r = Response.objects.create(
        assessment=_assessment(), csf_subcategory_id=_ids()[0], response="Partial", notes="Line one\nLine two"
    )
    r.refresh_from_db()

    assert r.notes == "Line one\nLine two"


def test_updated_at_changes_on_save():
    _, Response = _models()
    r = Response.objects.create(assessment=_assessment(), csf_subcategory_id=_ids()[0], response="Yes")
    first = r.updated_at
    r.response = "No"
    r.save()
    r.refresh_from_db()

    assert first.tzinfo is not None
    assert r.updated_at > first
