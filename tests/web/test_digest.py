"""`lookup_digest`: the SHA-256 of `csf_lookup.csv` as loaded at boot (plan T-49, T-50; INV-8; design §8).

Each test imports the code under test inside the test, so the file is collected before it exists.
"""

import hashlib
import shutil

from django.conf import settings


def test_the_digest_is_the_sha_256_of_the_loaded_file():
    from csflite.assessments.lookup import lookup_digest

    with open(settings.CSFLITE_CSF_LOOKUP, "rb") as f:
        assert lookup_digest() == hashlib.sha256(f.read()).hexdigest()


def test_the_digest_is_taken_at_boot_not_on_each_call(tmp_path, monkeypatch):
    from csflite.assessments import lookup

    path = tmp_path / "csf_lookup.csv"
    shutil.copyfile(settings.CSFLITE_CSF_LOOKUP, path)
    monkeypatch.setattr(lookup, "_loaded", lookup.load(path))
    at_boot = lookup.lookup_digest()

    path.write_bytes(path.read_bytes() + b"\n")

    assert lookup.lookup_digest() == at_boot


def test_the_digest_follows_the_file_that_was_loaded(tmp_path, monkeypatch):
    from csflite.assessments import lookup

    shipped = lookup.lookup_digest()
    path = tmp_path / "other.csv"
    with open(settings.CSFLITE_CSF_LOOKUP, "rb") as f:
        path.write_bytes(f.read().rstrip(b"\r\n"))  # same rows, different bytes
    monkeypatch.setattr(lookup, "_loaded", lookup.load(path))

    assert lookup.lookup_digest() == hashlib.sha256(path.read_bytes()).hexdigest()
    assert lookup.lookup_digest() != shipped
