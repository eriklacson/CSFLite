"""Forms for CSFLite. Intake validation lives here (CO-5)."""

import csv
import io
import os
from collections import Counter

from django import forms

from csflite.assessments.lookup import get_lookup
from csflite.assessments.models import NOTES_MAX  # INV-36

NAME_MAX = 200  # INV-35


class ScopeForm(forms.Form):
    """The Scope screen: the organization name, 1 to 200 characters after trimming (INV-35)."""

    organization = forms.CharField(
        max_length=NAME_MAX,
        strip=True,
        error_messages={
            "required": "Enter the organization name.",
            "max_length": f"Use {NAME_MAX} characters or fewer.",
        },
    )


ANSWERS = ("Yes", "Partial", "No")  # INV-1: exact and case-sensitive


class SectionForm(forms.Form):
    """One section screen: an answer and notes for each of its lookup rows (CO-5, INV-1, INV-4).

    Only the section's own subcategory IDs become fields, so any other posted name is ignored. Every answer
    is required, and nothing is defaulted. The answer is posted under the subcategory ID, the notes under
    `notes-` and the ID.
    """

    def __init__(self, rows, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.ids = [row["csf_subcategory_id"] for row in rows]
        for sid in self.ids:
            self.fields[sid] = forms.ChoiceField(
                choices=[(a, a) for a in ANSWERS],
                error_messages={"required": "Answer this question.", "invalid_choice": "Choose Yes, Partial or No."},
            )
            self.fields[f"notes-{sid}"] = forms.CharField(
                required=False,
                strip=False,
                max_length=NOTES_MAX,
                error_messages={"max_length": f"Use {NOTES_MAX:,} characters or fewer."},
            )

    def answers(self):
        """{subcategory ID: (response, notes)} from a valid form."""
        return {sid: (self.cleaned_data[sid], self.cleaned_data[f"notes-{sid}"]) for sid in self.ids}


EVIDENCE_EXTENSIONS = ("pdf", "png", "jpg", "jpeg", "docx", "xlsx", "pptx", "csv", "txt")  # INV-3
EVIDENCE_MAX_BYTES = 26_214_400  # 25 MB (INV-3)
EVIDENCE_MAX_FILES = 10  # per question (standards §6, G-22)


class EvidenceForm(forms.Form):
    """One uploaded evidence file (CO-5, INV-3). `existing` is the question's current file count.

    The name ending is checked, not the contents (OI-6).
    """

    file = forms.FileField(error_messages={"required": "Choose a file first.", "empty": "The file is empty."})

    def __init__(self, existing, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.existing = existing

    def clean_file(self):
        upload = self.cleaned_data["file"]
        if os.path.splitext(upload.name)[1].lower().lstrip(".") not in EVIDENCE_EXTENSIONS:
            raise forms.ValidationError("This file type is not allowed. Use " + ", ".join(EVIDENCE_EXTENSIONS) + ".")
        if upload.size > EVIDENCE_MAX_BYTES:
            raise forms.ValidationError("The file is larger than 25 MB.")
        if self.existing >= EVIDENCE_MAX_FILES:
            raise forms.ValidationError(f"This question already has {EVIDENCE_MAX_FILES} files.")
        return upload


IMPORT_MAX_BYTES = 1_048_576  # 1 MB (standards §6, G-22)
IMPORT_COLUMNS = ("csf_function", "csf_subcategory_id", "csf_subcategory_name", "response")  # as the CLI requires

# The reader refuses a long value on its own, without saying which row. Let a whole file's worth through, so the
# notes check below can name the subcategory (INV-36).
csv.field_size_limit(IMPORT_MAX_BYTES)


class ImportForm(ScopeForm):
    """The import page: the organization name and a checklist CSV (design §14; CO-5, INV-1, INV-2).

    Every problem in the file is reported at once, by subcategory ID. `rows` holds what was read, even from a
    rejected file, so the view can put it to the scoring guard too. Unknown IDs are not checked here (CO-5).
    The name and function columns are read by nothing: names come from the lookup.
    """

    file = forms.FileField(error_messages={"required": "Choose a CSV file.", "empty": "The file is empty."})

    rows = ()

    def clean_file(self):
        upload = self.cleaned_data["file"]
        if upload.size > IMPORT_MAX_BYTES:
            raise forms.ValidationError("The file is larger than 1 MB.")
        try:
            reader = csv.DictReader(io.StringIO(upload.read().decode("utf-8-sig"), newline=""))
            columns = reader.fieldnames or []
            numbered = [(reader.line_num, row) for row in reader]
        except (UnicodeDecodeError, csv.Error):
            raise forms.ValidationError("The file is not a UTF-8 CSV file.") from None

        missing_columns = [c for c in IMPORT_COLUMNS if c not in columns]
        if missing_columns:
            raise forms.ValidationError(f"Missing columns: {', '.join(missing_columns)}.")

        errors, rows = [], []
        for line, row in numbered:
            if None in row:  # DictReader collects the values past the last column under None
                errors.append(f"Line {line} has more values than the header.")
            elif not row["csf_subcategory_id"]:
                errors.append(f"Line {line} has no subcategory ID.")
            else:
                rows.append(row)
        self.rows = rows
        errors += self._row_errors(rows)
        if errors:
            raise forms.ValidationError(errors)
        return rows

    @staticmethod
    def _row_errors(rows):
        found = Counter(row["csf_subcategory_id"] for row in rows)
        problems = (
            (
                "Missing subcategories",
                [r["csf_subcategory_id"] for r in get_lookup().rows if not found[r["csf_subcategory_id"]]],
            ),
            ("Repeated subcategories", [sid for sid, count in found.items() if count > 1]),
            (
                "Response must be exactly Yes, Partial or No",
                [row["csf_subcategory_id"] for row in rows if row["response"] not in ANSWERS],
            ),
            (
                f"Notes are longer than {NOTES_MAX:,} characters",
                [row["csf_subcategory_id"] for row in rows if len(row.get("notes") or "") > NOTES_MAX],
            ),
        )
        return [f"{label}: {', '.join(ids)}." for label, ids in problems if ids]

    def answers(self):
        """{subcategory ID: (response, notes)} from a valid form."""
        return {r["csf_subcategory_id"]: (r["response"], r.get("notes") or "") for r in self.cleaned_data["file"]}
