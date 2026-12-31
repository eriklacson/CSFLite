"""Assessment data (design §8, schema M-2 to M-5). Models are added step by step.

Phase 4 has no tenancy: no `organization_id` and no Organization model (INV-34, G-1).
Reference data stays in `csf_lookup.csv`, never in the database (CO-7).
"""

import logging
import os
import uuid

from django.core.exceptions import ValidationError
from django.core.validators import MaxLengthValidator
from django.db import models, transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver

logger = logging.getLogger(__name__)

NOTES_MAX = 10_000  # INV-36: on every route, so the form and the Step 10 import share it


class Assessment(models.Model):
    """One engagement (schema M-2). Status changes follow INV-33 (G-12)."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        IN_PROGRESS = "in_progress", "In progress"
        COMPLETED = "completed", "Completed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)  # INV-21
    label = models.TextField()  # the organization name. Never logged (standards §4)
    status = models.CharField(max_length=11, choices=Status.choices, default=Status.DRAFT)
    created_at = models.DateTimeField(auto_now_add=True)  # timezone-aware UTC (USE_TZ, INV-21)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]  # the list at / is newest first (standards §6, G-22)

    def __str__(self):
        return str(self.id)


def _known_subcategory(value):
    """INV-4: the ID must be one of the 25 rows of csf_lookup.csv, as loaded at boot."""
    from csflite.assessments.lookup import get_lookup

    if value not in {row["csf_subcategory_id"] for row in get_lookup().rows}:
        raise ValidationError("Unknown CSF subcategory.", code="unknown_subcategory")


class Response(models.Model):
    """The answer to one of the 25 questions in one assessment (schema M-3).

    `response` stays empty until answered and is never defaulted (INV-1). Every save runs the model's checks,
    so an unknown subcategory or a wrong value is refused (INV-1, INV-4). The database refuses a wrong value too.
    """

    class Answer(models.TextChoices):
        YES = "Yes", "Yes"
        PARTIAL = "Partial", "Partial"
        NO = "No", "No"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)  # INV-21
    assessment = models.ForeignKey(Assessment, on_delete=models.CASCADE, related_name="responses")  # INV-22
    csf_subcategory_id = models.CharField(max_length=16, validators=[_known_subcategory])
    response = models.CharField(max_length=7, choices=Answer.choices, null=True, blank=True)  # never logged (§4)
    notes = models.TextField(
        blank=True, default="", validators=[MaxLengthValidator(NOTES_MAX)]
    )  # never logged (§4). Not read by scoring or exports
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["assessment", "csf_subcategory_id"], name="one_response_per_subcategory"),
            models.CheckConstraint(
                condition=models.Q(response__in=["Yes", "Partial", "No"]) | models.Q(response__isnull=True),
                name="response_is_yes_partial_or_no",
            ),
        ]

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return str(self.id)


def _evidence_key(instance, filename):
    """`<assessment id>/<random name>.<ext>` (INV-12, G-2). Only the extension comes from the uploaded name."""
    ext = os.path.splitext(filename)[1].lower()
    return f"{instance.response.assessment_id}/{uuid.uuid4().hex}{ext}"


class Evidence(models.Model):
    """One uploaded file attached to a response (schema M-4). Scoring and exports never read it (INV-6).

    The file lives under `CSFLITE_MEDIA_ROOT`. The original filename is kept only here and is never logged.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)  # INV-21
    response = models.ForeignKey(
        Response, on_delete=models.CASCADE, related_name="files"
    )  # INV-22. Not `evidence`: that name is reference data
    file = models.FileField(upload_to=_evidence_key, max_length=100, unique=True)
    original_filename = models.CharField(max_length=255)
    size_bytes = models.PositiveIntegerField()
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["uploaded_at", "id"]

    def __str__(self):
        return str(self.id)


@receiver(post_delete, sender=Evidence)
def _delete_stored_file(sender, instance, **kwargs):
    """Delete the file once its row is gone for good (INV-13, INV-22, G-11).

    This also runs for rows removed by a cascade. A failed file delete leaves an unused file and is logged.
    """
    name, storage, evidence_id = instance.file.name, instance.file.storage, instance.pk

    def delete():
        try:
            storage.delete(name)
        except OSError as error:
            logger.error("Evidence %s: the stored file could not be deleted (%s).", evidence_id, type(error).__name__)

    transaction.on_commit(delete)


class ImmutableResult(Exception):
    """A saved Result was about to be changed (INV-8)."""


class ResultQuerySet(models.QuerySet):
    """The bulk routes skip `save()`, so they are refused here (INV-8). Deleting still works (INV-22)."""

    def update(self, **kwargs):
        raise ImmutableResult("A Result cannot be updated.")

    def bulk_update(self, *args, **kwargs):
        raise ImmutableResult("A Result cannot be updated.")

    def bulk_create(self, *args, **kwargs):
        # With `update_conflicts` this overwrites rows. Nothing needs to create Results in bulk.
        raise ImmutableResult("Results are created one at a time.")


class Result(models.Model):
    """An immutable scored snapshot of an assessment (schema M-5). An assessment can have many (G-3)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)  # INV-21
    assessment = models.ForeignKey(Assessment, on_delete=models.CASCADE, related_name="results")  # INV-22
    assessment_json = models.JSONField()  # the rows of governance_assessment.csv, in order. Never logged
    heatmap_json = models.JSONField()  # the rows of governance_heatmap.csv, in order. Never logged
    lookup_digest = models.CharField(max_length=64)  # INV-8
    generated_at = models.DateTimeField(auto_now_add=True)

    objects = ResultQuerySet.as_manager()

    class Meta:
        ordering = ["-generated_at"]  # the first is the current one

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ImmutableResult("A Result cannot be updated.")
        kwargs["force_insert"] = True  # an existing key fails instead of overwriting that row
        super().save(*args, **kwargs)

    def __str__(self):
        return str(self.id)
