"""The Assessment model (plan T-40, T-41; INV-21, INV-33, INV-34; schema M-2).

Each test imports the model inside the test, so the file is collected before the model exists.
"""

import uuid
from datetime import UTC

import pytest

pytestmark = pytest.mark.django_db


def _model():
    from csflite.assessments.models import Assessment

    return Assessment


def test_primary_key_is_a_uuid():
    """INV-21."""
    Assessment = _model()
    a = Assessment.objects.create(label="Example Org")

    assert isinstance(a.pk, uuid.UUID)
    assert Assessment._meta.pk.name == "id"


def test_created_at_is_utc():
    """INV-21."""
    a = _model().objects.create(label="Example Org")
    a.refresh_from_db()

    assert a.created_at.tzinfo is not None
    assert a.created_at.utcoffset().total_seconds() == 0
    assert a.created_at.astimezone(UTC) == a.created_at


def test_fields_match_schema_m2():
    """schema M-2: id, label, status, created_at, completed_at. Nothing else."""
    names = {f.name for f in _model()._meta.get_fields() if f.concrete}

    assert names == {"id", "label", "status", "created_at", "completed_at"}


def test_no_tenancy_fields():
    """INV-34 (G-1): no organization column and no Organization model in Phase 4."""
    from django.apps import apps

    names = {f.name for f in _model()._meta.get_fields()}
    assert not any("organization" in n or "tenant" in n for n in names)
    assert not any(m.__name__ == "Organization" for m in apps.get_models())


def test_a_new_assessment_is_a_draft():
    """INV-33 (G-12): an assessment starts as draft, with no finish time."""
    a = _model().objects.create(label="Example Org")
    a.refresh_from_db()

    assert a.status == "draft"
    assert a.completed_at is None


def test_status_allows_only_the_three_states():
    """schema M-2, INV-33: draft, in_progress, completed."""
    field = _model()._meta.get_field("status")

    assert [value for value, _ in field.choices] == ["draft", "in_progress", "completed"]


def test_an_unknown_status_is_rejected():
    from django.core.exceptions import ValidationError

    a = _model()(label="Example Org", status="archived")

    with pytest.raises(ValidationError):
        a.full_clean()


def test_label_is_required():
    from django.core.exceptions import ValidationError

    a = _model()(label="")

    with pytest.raises(ValidationError):
        a.full_clean()


def test_newest_first_by_default():
    """standards §6 (G-22): the list at / is newest first."""
    Assessment = _model()
    old = Assessment.objects.create(label="Old")
    new = Assessment.objects.create(label="New")

    assert list(Assessment.objects.all()) == [new, old]
