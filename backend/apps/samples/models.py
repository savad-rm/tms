from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from apps.common.models import AuditedModel
from apps.tenders.models import Tender, TenderItem


class SampleRequest(AuditedModel):
    class Status(models.TextChoices):
        REQUESTED = "requested", "Requested"
        APPROVED = "approved", "Approved"
        PREPARED = "prepared", "Prepared"
        DISPATCHED = "dispatched", "Dispatched"
        DELIVERED = "delivered", "Delivered"
        EVALUATED = "evaluated", "Evaluated"
        RETURNED = "returned", "Returned"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    class EvaluationResult(models.TextChoices):
        ACCEPTED = "accepted", "Accepted"
        REJECTED = "rejected", "Rejected"
        CONDITIONAL = "conditional", "Conditional"

    tender = models.ForeignKey(Tender, on_delete=models.PROTECT, related_name="sample_requests")
    tender_item = models.ForeignKey(TenderItem, on_delete=models.PROTECT, related_name="sample_requests")
    quantity = models.DecimalField(
        max_digits=18, decimal_places=4, validators=[MinValueValidator(Decimal("0.0001"))]
    )
    unit_of_measure_snapshot = models.CharField(max_length=32)
    purpose = models.TextField()
    required_by = models.DateField(null=True, blank=True)
    return_required = models.BooleanField(default=False)
    expected_return_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.REQUESTED)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="assigned_sample_requests",
    )
    dispatch_reference = models.CharField(max_length=160, blank=True)
    carrier = models.CharField(max_length=120, blank=True)
    tracking_number = models.CharField(max_length=160, blank=True)
    dispatched_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    returned_at = models.DateTimeField(null=True, blank=True)
    evaluation_result = models.CharField(max_length=16, choices=EvaluationResult.choices, blank=True)
    evaluation_notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        permissions = [
            ("approve_sample", "Can approve sample requests"),
            ("transition_sample", "Can transition sample requests"),
            ("evaluate_sample", "Can evaluate delivered samples"),
        ]
        indexes = [models.Index(fields=["tender", "status"])]


class SampleStatusHistory(models.Model):
    id = models.BigAutoField(primary_key=True)
    sample = models.ForeignKey(SampleRequest, on_delete=models.PROTECT, related_name="status_history")
    from_status = models.CharField(max_length=16)
    to_status = models.CharField(max_length=16)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    reason = models.TextField(blank=True)
    occurred_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-occurred_at"]
