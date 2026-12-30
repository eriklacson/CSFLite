"""The Result model (plan T-49, T-51; INV-8, INV-21, INV-22, INV-34; schema M-5; G-3).

Each test imports the model inside the test, so the file is collected before the model exists.
"""

import uuid

import pytest

pytestmark = pytest.mark.django_db

ROW = {"csf_subcategory_id": "GV.PO-01", "weight": 1.5, "score": 1.0}


def _models():
    from csflite.assessments.models import Assessment, Result

    return Assessment, Result


def _assessment():
    Assessment, _ = _models()
    return Assessment.objects.create(label="Example Org")


def _result(assessment=None, digest="a" * 64):
    _, Result = _models()
    return Result.objects.create(
        assessment=assessment or _assessment(), assessment_json=[ROW], heatmap_json=[ROW], lookup_digest=digest
    )


def test_fields_match_schema_m5():
    _, Result = _models()
    names = {f.name for f in Result._meta.get_fields() if f.concrete}

    assert names == {"id", "assessment", "assessment_json", "heatmap_json", "lookup_digest", "generated_at"}


def test_no_tenancy_fields():
    """INV-34."""
    _, Result = _models()

    assert not any("organization" in f.name or "tenant" in f.name for f in Result._meta.get_fields())


def test_uuid_key_and_utc_time():
    """INV-21."""
    r = _result()
    r.refresh_from_db()

    assert isinstance(r.pk, uuid.UUID)
    assert r.generated_at.utcoffset().total_seconds() == 0


def test_json_keeps_the_column_order():
    """The exports take their columns from the first row (step 8)."""
    r = _result()
    r.refresh_from_db()

    assert list(r.assessment_json[0]) == list(ROW)
    assert list(r.heatmap_json[0]) == list(ROW)


def test_an_assessment_can_have_many_results_newest_first():
    """G-3: old Results are kept."""
    a = _assessment()
    first = _result(a)
    second = _result(a)

    assert list(a.results.all()) == [second, first]


def test_a_saved_result_cannot_be_saved_again():
    """INV-8."""
    from csflite.assessments.models import ImmutableResult

    _, Result = _models()
    r = _result()
    r.lookup_digest = "b" * 64

    with pytest.raises(ImmutableResult):
        r.save()
    with pytest.raises(ImmutableResult):
        r.save(update_fields=["lookup_digest"])
    assert Result.objects.get(pk=r.pk).lookup_digest == "a" * 64


def test_a_new_object_with_an_old_key_does_not_overwrite():
    """INV-8."""
    from django.db import IntegrityError, transaction

    _, Result = _models()
    r = _result()
    clone = Result(id=r.id, assessment=r.assessment, assessment_json=[], heatmap_json=[], lookup_digest="b" * 64)

    with pytest.raises(IntegrityError), transaction.atomic():
        clone.save()
    assert Result.objects.get(pk=r.pk).lookup_digest == "a" * 64


def test_queryset_writes_are_refused():
    """INV-8: the bulk routes skip save()."""
    from csflite.assessments.models import ImmutableResult

    _, Result = _models()
    r = _result()

    with pytest.raises(ImmutableResult):
        Result.objects.update(lookup_digest="b" * 64)
    with pytest.raises(ImmutableResult):
        r.assessment.results.update(lookup_digest="b" * 64)
    with pytest.raises(ImmutableResult):
        Result.objects.bulk_update([r], ["lookup_digest"])
    with pytest.raises(ImmutableResult):
        Result.objects.bulk_create([r], update_conflicts=True, update_fields=["lookup_digest"], unique_fields=["id"])
    assert Result.objects.get(pk=r.pk).lookup_digest == "a" * 64


def test_deleting_an_assessment_deletes_its_results():
    """INV-22."""
    _, Result = _models()
    a = _assessment()
    _result(a)
    _result(a)
    kept = _result()

    a.delete()

    assert list(Result.objects.all()) == [kept]
