"""The reference data: `csf_lookup.csv`, loaded once at startup (CO-7, design §8).

The file is read and checked when Django starts. A missing, unreadable or invalid file stops the app
with an error that names the path and the `CSFLITE_CSF_LOOKUP` setting (F-9, G-18). After that the
app never reads the file again. The rows live in memory only, never in the database.

The checks are a subset of the ones `tests/test_csf_lookup_data.py` runs on the shipped file (INV-10, F-9).
Two of those run only in the test suite, because the image does not ship their inputs: the match with
the checklist template's IDs, and the CSWP 29 ID list (INV-27).
"""

import csv
import hashlib
import io
import re
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType

from django.core.exceptions import ImproperlyConfigured

SETTING = "CSFLITE_CSF_LOOKUP"

COLUMNS = [
    "csf_subcategory_id",
    "csf_function",
    "csf_subcategory_name",
    "question",
    "evidence",
    "weight",
    "recommendation",
    "csf_outcome",
]
ROW_COUNT = 25  # fixed by ADR-0002
ID_PATTERN = re.compile(r"^(GV|ID|PR|DE|RS|RC)\.[A-Z]{2}-\d{2}$")
FUNCTION_BY_PREFIX = {
    "GV": "Govern",
    "ID": "Identify",
    "PR": "Protect",
    "DE": "Detect",
    "RS": "Respond",
    "RC": "Recover",
}


@dataclass(frozen=True)
class Lookup:
    """The loaded rows, in file order, and the SHA-256 of the file's bytes (`lookup_digest`, design §8)."""

    path: Path
    rows: tuple
    digest: str


_loaded = None


def _problems(header, body):
    """One message per defect. Empty means valid."""
    if header != COLUMNS:
        return [f"the header is {header}, expected {COLUMNS}"]
    problems = []
    if len(body) != ROW_COUNT:
        problems.append(f"it has {len(body)} rows, expected {ROW_COUNT}")
    seen = set()
    for line_no, cells in enumerate(body, start=2):
        if len(cells) != len(header):
            problems.append(f"line {line_no} has {len(cells)} fields, expected {len(header)}")
            continue
        row = dict(zip(header, cells, strict=True))
        sub_id = row["csf_subcategory_id"]
        where = f"line {line_no} ({sub_id or 'no id'})"
        problems += [f"{where}: {c} is empty" for c in header if not row[c].strip()]
        if not ID_PATTERN.match(sub_id):
            problems.append(f"{where}: csf_subcategory_id is not a CSF 2.0 ID")
        elif row["csf_function"] != FUNCTION_BY_PREFIX[sub_id[:2]]:
            problems.append(f"{where}: csf_function should be {FUNCTION_BY_PREFIX[sub_id[:2]]!r}")
        if sub_id in seen:
            problems.append(f"{where}: duplicate csf_subcategory_id")
        seen.add(sub_id)
        try:
            weight = float(row["weight"])
        except ValueError:
            problems.append(f"{where}: weight {row['weight']!r} is not a number")
        else:
            if weight <= 0:
                problems.append(f"{where}: weight must be greater than zero")
    return problems


def _refuse(path, reason):
    return ImproperlyConfigured(
        f"CSFLite cannot start: the reference data at {path} {reason}. "
        f"Fix the file, or set {SETTING} to the path of a good csf_lookup.csv, then restart."
    )


def load(path):
    """Read and check the file at `path`. Raises ImproperlyConfigured if it is missing or invalid."""
    path = Path(path)
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise _refuse(path, f"cannot be read ({exc.strerror or exc})") from exc
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise _refuse(path, "is not UTF-8 text") from exc

    rows = list(csv.reader(io.StringIO(text, newline="")))
    if not rows:
        raise _refuse(path, "is empty")
    problems = _problems(rows[0], rows[1:])
    if problems:
        raise _refuse(path, "is not valid: " + "; ".join(problems[:5]))

    header = rows[0]
    records = tuple(MappingProxyType(dict(zip(header, cells, strict=True))) for cells in rows[1:])
    return Lookup(path=path, rows=records, digest=hashlib.sha256(data).hexdigest())


def load_at_startup():
    """Called once, when Django starts (AssessmentsConfig.ready)."""
    global _loaded
    from django.conf import settings

    _loaded = load(settings.CSFLITE_CSF_LOOKUP)


def lookup_digest():
    """The SHA-256 of the file loaded at boot. Each Result stores it (INV-8)."""
    return get_lookup().digest


def get_lookup():
    """The reference data loaded at startup."""
    if _loaded is None:
        raise RuntimeError("csf_lookup.csv has not been loaded. Django has not started.")
    return _loaded
