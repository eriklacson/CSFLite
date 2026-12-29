"""The Scope screen's form (INV-35, CHK-0015 F-7): 1 to 200 characters after trimming, checked in a Django form."""

import pytest

pytestmark = pytest.mark.django_db


def _count():
    from csflite.assessments.models import Assessment

    return Assessment.objects.count()


def test_scope_form_is_a_django_form():
    from django import forms

    from csflite.assessments.forms import ScopeForm

    assert issubclass(ScopeForm, forms.Form)


@pytest.mark.parametrize(("value", "valid"), [("a" * 200, True), ("a" * 201, False), ("  " + "a" * 200 + "  ", True)])
def test_scope_form_limits_the_name_to_200_characters(value, valid):
    from csflite.assessments.forms import ScopeForm

    form = ScopeForm({"organization": value})

    assert form.is_valid() is valid
    if valid:
        assert form.cleaned_data["organization"] == "a" * 200


@pytest.mark.usefixtures("local_mode")
def test_a_name_over_200_characters_is_rejected(client):
    r = client.post("/assessments/new", {"organization": "a" * 201})

    assert r.status_code == 200
    assert b"Use 200 characters or fewer." in r.content
    assert _count() == 0


@pytest.mark.usefixtures("local_mode")
def test_a_name_of_200_characters_is_accepted(client):
    r = client.post("/assessments/new", {"organization": "a" * 200})

    assert r.status_code == 302
    assert _count() == 1
