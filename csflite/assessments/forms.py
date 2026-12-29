"""Forms for CSFLite. Intake validation lives here (CO-5)."""

from django import forms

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
