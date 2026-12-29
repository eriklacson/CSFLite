"""Assessment data (design §8, schema M-2 to M-5). Models are added step by step.

Phase 4 has no tenancy: no `organization_id` and no Organization model (INV-34, G-1).
Reference data stays in `csf_lookup.csv`, never in the database (CO-7).
"""

import uuid

from django.db import models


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
