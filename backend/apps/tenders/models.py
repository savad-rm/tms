from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models

from apps.common.models import AuditedModel, TimeStampedModel
from apps.customers.models import Customer
from apps.products.models import Product


class NumberSequence(models.Model):
    key = models.CharField(max_length=32, primary_key=True)
    value = models.PositiveBigIntegerField(default=0)


class Tender(AuditedModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        OPEN = "open", "Open"
        RFQ_PREPARATION = "rfq_preparation", "RFQ preparation"
        RFQ_ISSUED = "rfq_issued", "RFQ issued"
        QUOTATION_COLLECTION = "quotation_collection", "Quotation collection"
        COMMERCIAL_PROPOSAL = "commercial_proposal", "Commercial proposal"
        TECHNICAL_PROPOSAL = "technical_proposal", "Technical proposal"
        INTERNAL_APPROVAL = "internal_approval", "Internal approval"
        READY_FOR_SUBMISSION = "ready_for_submission", "Ready for submission"
        SUBMITTED = "submitted", "Submitted"
        CLIENT_EVALUATION = "client_evaluation", "Client evaluation"
        AWARDED = "awarded", "Awarded"
        NOT_AWARDED = "not_awarded", "Not awarded"
        CLOSED = "closed", "Closed"
        CANCELLED = "cancelled", "Cancelled"
        ARCHIVED = "archived", "Archived"

    number = models.CharField(max_length=32, unique=True, editable=False)
    title = models.CharField(max_length=300)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="tenders")
    source = models.CharField(max_length=80)
    department = models.CharField(max_length=120)
    category = models.CharField(max_length=120)
    published_at = models.DateTimeField(null=True, blank=True)
    submission_deadline = models.DateTimeField()
    description = models.TextField(blank=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="owned_tenders"
    )
    status = models.CharField(max_length=32, choices=Status.choices, default=Status.DRAFT)
    loss_reason = models.TextField(blank=True)
    version = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ["submission_deadline", "number"]
        permissions = [
            ("transition_tender", "Can transition tender lifecycle"),
            ("assign_tender_team", "Can assign tender team"),
        ]
        indexes = [
            models.Index(fields=["status", "submission_deadline"]),
            models.Index(fields=["customer", "status"]),
        ]

    def __str__(self):
        return f"{self.number} — {self.title}"


class TenderTeam(TimeStampedModel):
    tender = models.ForeignKey(Tender, on_delete=models.CASCADE, related_name="team")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="tender_assignments"
    )
    responsibility = models.CharField(max_length=80)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["tender", "user", "responsibility"], name="uniq_tender_team_role")
        ]


class TenderItem(AuditedModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    tender = models.ForeignKey(Tender, on_delete=models.CASCADE, related_name="items")
    line_number = models.PositiveIntegerField()
    product = models.ForeignKey(
        Product, null=True, blank=True, on_delete=models.PROTECT, related_name="tender_items"
    )
    description = models.TextField()
    specification = models.TextField(blank=True)
    quantity = models.DecimalField(
        max_digits=18,
        decimal_places=4,
        validators=[MinValueValidator(Decimal("0.0001"))],
    )
    unit_of_measure = models.CharField(max_length=32)
    preferred_brand = models.CharField(max_length=120, blank=True)
    preferred_manufacturer = models.CharField(max_length=180, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT)

    class Meta:
        ordering = ["line_number"]
        constraints = [
            models.UniqueConstraint(fields=["tender", "line_number"], name="uniq_tender_line_number")
        ]


class TenderStatusHistory(models.Model):
    id = models.BigAutoField(primary_key=True)
    tender = models.ForeignKey(Tender, on_delete=models.PROTECT, related_name="status_history")
    from_status = models.CharField(max_length=32)
    to_status = models.CharField(max_length=32)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    reason = models.TextField(blank=True)
    occurred_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-occurred_at"]


class TenderSubmission(AuditedModel):
    tender = models.ForeignKey(Tender, on_delete=models.PROTECT, related_name="submissions")
    sequence = models.PositiveIntegerField()
    commercial_proposal = models.ForeignKey(
        "proposals.CommercialProposal", on_delete=models.PROTECT, related_name="submissions"
    )
    technical_proposal = models.ForeignKey(
        "proposals.TechnicalProposal", on_delete=models.PROTECT, related_name="submissions"
    )
    package_manifest = models.JSONField(default=dict)
    channel = models.CharField(max_length=80)
    submitted_at = models.DateTimeField()
    acknowledgement_reference = models.CharField(max_length=160, blank=True)
    acknowledgement_received_at = models.DateTimeField(null=True, blank=True)
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="tender_submissions"
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-submitted_at"]
        constraints = [
            models.UniqueConstraint(fields=["tender", "sequence"], name="uniq_tender_submission_sequence")
        ]
        permissions = [("submit_tender", "Can record a controlled tender submission")]


class TenderOutcome(AuditedModel):
    class Decision(models.TextChoices):
        AWARDED = "awarded", "Awarded"
        NOT_AWARDED = "not_awarded", "Not awarded"

    tender = models.OneToOneField(Tender, on_delete=models.PROTECT, related_name="outcome")
    decision = models.CharField(max_length=16, choices=Decision.choices)
    decision_date = models.DateField()
    customer_reference = models.CharField(max_length=160, blank=True)
    award_value = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0"))],
    )
    currency = models.CharField(
        max_length=3,
        blank=True,
        validators=[RegexValidator(r"^[A-Z]{3}$", "Use a three-letter uppercase currency code.")],
    )
    awarded_scope = models.TextField(blank=True)
    loss_reason = models.TextField(blank=True)
    comments = models.TextField(blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="recorded_tender_outcomes"
    )
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        permissions = [
            ("record_tender_outcome", "Can record a tender outcome"),
            ("correct_tender_outcome", "Can correct tender outcome details"),
        ]


class TenderOutcomeHistory(models.Model):
    id = models.BigAutoField(primary_key=True)
    outcome = models.ForeignKey(TenderOutcome, on_delete=models.PROTECT, related_name="history")
    previous_values = models.JSONField(default=dict)
    new_values = models.JSONField(default=dict)
    reason = models.TextField()
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    occurred_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-occurred_at"]
