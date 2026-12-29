"""Forms for CSFLite. Intake validation lives here (CO-5)."""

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
