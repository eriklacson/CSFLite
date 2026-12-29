"""The reference data is loaded once at startup from `CSFLITE_CSF_LOOKUP` (plan T-30, CO-7, F-9).

A missing, unreadable or invalid `csf_lookup.csv` stops the app at startup. The error names the path it
tried and the setting, so the operator can fix the file or point the setting at another one (G-18).
The path stays a setting, with the shipped file as its default (G-26).

Each test imports the code under test inside the test, so a missing module fails the test rather than
stopping collection.
"""

import csv
import hashlib
import io
import shutil
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SHIPPED = PROJECT_ROOT / "data" / "csf_lookup.csv"
SETTING = "CSFLITE_CSF_LOOKUP"
REFERENCE_FIELDS = {"weight", "recommendation", "question", "evidence", "csf_subcategory_name", "csf_outcome"}


def _good_copy(tmp_path):
    path = tmp_path / "lookup.csv"
    shutil.copyfile(SHIPPED, path)
    return path


def _broken(tmp_path, change):
    path = _good_copy(tmp_path)
    path.write_text(change(path.read_text(encoding="utf-8")), encoding="utf-8")
    return path


def _drop_last_row(text):
    return "".join(text.splitlines(keepends=True)[:-1])


def _bad_weight(text):
    rows = list(csv.reader(io.StringIO(text)))
    rows[1][rows[0].index("weight")] = "heavy"
    out = io.StringIO()
    csv.writer(out, lineterminator="\n").writerows(rows)
    return out.getvalue()


BROKEN = {
    "empty file": lambda text: "",
    "wrong header": lambda text: text.replace("weight", "wieght", 1),
    "missing row": _drop_last_row,
    "weight not a number": _bad_weight,
}


# --- the setting -------------------------------------------------------------------------------


def test_the_path_defaults_to_the_shipped_file(load_settings):
    assert Path(load_settings()[SETTING]) == SHIPPED


def test_the_operator_can_change_the_path(load_settings, tmp_path):
    other = _good_copy(tmp_path)

    assert Path(load_settings(**{SETTING: str(other)})[SETTING]) == other


# --- loading -----------------------------------------------------------------------------------


def test_a_good_file_loads_its_25_rows_and_digest(tmp_path):
    from csflite.assessments import lookup

    path = _good_copy(tmp_path)
    loaded = lookup.load(path)

    assert len(loaded.rows) == 25
    assert loaded.digest == hashlib.sha256(path.read_bytes()).hexdigest()


def test_rows_keep_the_file_order_and_columns(tmp_path):
    from csflite.assessments import lookup

    with open(SHIPPED, newline="", encoding="utf-8") as f:
        expected = list(csv.DictReader(f))

    assert [dict(r) for r in lookup.load(_good_copy(tmp_path)).rows] == expected


def test_a_missing_file_names_the_path_and_the_setting(tmp_path):
    from django.core.exceptions import ImproperlyConfigured

    from csflite.assessments import lookup

    missing = tmp_path / "nope.csv"
    with pytest.raises(ImproperlyConfigured) as err:
        lookup.load(missing)

    assert str(missing) in str(err.value)
    assert SETTING in str(err.value)


@pytest.mark.parametrize("change", BROKEN.values(), ids=BROKEN.keys())
def test_an_invalid_file_names_the_path_and_the_setting(tmp_path, change):
    from django.core.exceptions import ImproperlyConfigured

    from csflite.assessments import lookup

    path = _broken(tmp_path, change)
    with pytest.raises(ImproperlyConfigured) as err:
        lookup.load(path)

    assert str(path) in str(err.value)
    assert SETTING in str(err.value)


# --- at startup --------------------------------------------------------------------------------

STARTUP = (
    "import django\n"
    "django.setup()\n"
    "from csflite.assessments import lookup\n"
    "print(len(lookup.get_lookup().rows), lookup.get_lookup().digest)\n"
)


def test_the_app_loads_the_file_at_startup(run_settings, tmp_path):
    path = _good_copy(tmp_path)
    r = run_settings(STARTUP, **{SETTING: str(path)})

    assert r.returncode == 0, r.stderr[-2000:]
    assert r.stdout.split() == ["25", hashlib.sha256(path.read_bytes()).hexdigest()]


def test_the_app_does_not_start_when_the_file_is_missing(run_settings, tmp_path):
    missing = tmp_path / "nope.csv"
    r = run_settings("import django\ndjango.setup()\n", **{SETTING: str(missing)})

    assert r.returncode != 0
    assert str(missing) in r.stderr
    assert SETTING in r.stderr


def test_the_app_does_not_start_when_the_file_is_invalid(run_settings, tmp_path):
    path = _broken(tmp_path, _drop_last_row)
    r = run_settings("import django\ndjango.setup()\n", **{SETTING: str(path)})

    assert r.returncode != 0
    assert str(path) in r.stderr
    assert SETTING in r.stderr


def test_the_file_is_read_once(run_settings, tmp_path):
    """After startup the app never reads the file again, so deleting it changes nothing."""
    path = _good_copy(tmp_path)
    code = (
        "import django, os\n"
        "django.setup()\n"
        "from csflite.assessments import lookup\n"
        "first = lookup.get_lookup()\n"
        f"os.remove({str(path)!r})\n"
        "print(lookup.get_lookup() is first, len(lookup.get_lookup().rows))\n"
    )
    r = run_settings(code, **{SETTING: str(path)})

    assert r.returncode == 0, r.stderr[-2000:]
    assert r.stdout.split() == ["True", "25"]


# --- never in the database ---------------------------------------------------------------------


def test_the_loaded_rows_cannot_be_changed(tmp_path):
    from csflite.assessments import lookup

    loaded = lookup.load(_good_copy(tmp_path))

    with pytest.raises(TypeError):
        loaded.rows[0]["weight"] = "9"


def test_no_model_holds_reference_data():
    from django.apps import apps

    from csflite.assessments import lookup  # noqa: F401  the module must exist for this guard to mean anything

    for model in apps.get_app_config("assessments").get_models():
        names = {f.name for f in model._meta.get_fields()}
        assert names.isdisjoint(REFERENCE_FIELDS), f"{model.__name__} holds reference data"
