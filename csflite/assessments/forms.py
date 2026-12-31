"""Forms for CSFLite. Intake validation lives here (CO-5)."""

import os

from django import forms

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
