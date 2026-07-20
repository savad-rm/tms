import uuid
from decimal import ROUND_HALF_UP, Decimal

from django.core.validators import MinValueValidator, RegexValidator
from django.db import models

from apps.approvals.models import ApprovalInstance
from apps.common.models import AuditedModel
from apps.rfqs.models import QuotationLine, Rfq
from apps.tenders.models import Tender, TenderItem

currency_validator = RegexValidator(r"^[A-Z]{3}$", "Use a three-letter uppercase currency code.")
FOUR_PLACES = Decimal("0.0001")


class CommercialProposal(AuditedModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PENDING_APPROVAL = "pending_approval", "Pending approval"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        LOCKED = "locked", "Locked"
        SUBMITTED = "submitted", "Submitted"
        ARCHIVED = "archived", "Archived"

    tender = models.ForeignKey(Tender, on_delete=models.PROTECT, related_name="commercial_proposals")
    source_rfq = models.ForeignKey(
        Rfq, null=True, blank=True, on_delete=models.PROTECT, related_name="commercial_proposals"
    )
    version = models.PositiveIntegerField()
    revision_reason = models.CharField(max_length=500)
    currency = models.CharField(max_length=3, validators=[currency_validator])
    valid_until = models.DateField(null=True, blank=True)
    delivery_terms = models.TextField(blank=True)
    payment_terms = models.TextField(blank=True)
    exclusions = models.TextField(blank=True)
    customer_notes = models.TextField(blank=True)
    internal_notes = models.TextField(blank=True)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.DRAFT)
    approval = models.OneToOneField(
        ApprovalInstance, null=True, blank=True, on_delete=models.PROTECT, related_name="commercial_proposal"
    )

    class Meta:
        ordering = ["tender__number", "-version"]
        constraints = [
            models.UniqueConstraint(fields=["tender", "version"], name="uniq_commercial_proposal_version")
        ]
        permissions = [
            ("override_proposal_price", "Can use manual proposal pricing source"),
            ("view_proposal_cost", "Can view internal proposal cost and margin"),
            ("lock_commercial_proposal", "Can lock approved commercial proposals"),
        ]

    @property
    def total_amount(self):
        return sum((line.line_total for line in self.lines.all()), Decimal("0"))

    def __str__(self):
        return f"{self.tender.number} commercial v{self.version}"


class CommercialProposalLine(AuditedModel):
    proposal = models.ForeignKey(CommercialProposal, on_delete=models.CASCADE, related_name="lines")
    tender_item = models.ForeignKey(TenderItem, on_delete=models.PROTECT)
    source_quotation_line = models.ForeignKey(
        QuotationLine, null=True, blank=True, on_delete=models.PROTECT, related_name="proposal_lines"
    )
    description_snapshot = models.TextField()
    quantity = models.DecimalField(
        max_digits=18, decimal_places=4, validators=[MinValueValidator(FOUR_PLACES)]
    )
    unit_of_measure_snapshot = models.CharField(max_length=32)
    supplier_unit_cost = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    freight_unit = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    customs_unit = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    tax_unit = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    other_cost_unit = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    markup_percent = models.DecimalField(max_digits=9, decimal_places=4, default=0)
    discount_unit = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    manual_override_reason = models.CharField(max_length=500, blank=True)

    class Meta:
        ordering = ["tender_item__line_number"]
        constraints = [
            models.UniqueConstraint(fields=["proposal", "tender_item"], name="uniq_commercial_tender_item"),
            models.CheckConstraint(
                condition=(
                    models.Q(supplier_unit_cost__gte=0)
                    & models.Q(freight_unit__gte=0)
                    & models.Q(customs_unit__gte=0)
                    & models.Q(tax_unit__gte=0)
                    & models.Q(other_cost_unit__gte=0)
                    & models.Q(markup_percent__gte=0)
                    & models.Q(discount_unit__gte=0)
                ),
                name="commercial_line_nonnegative_values",
            ),
        ]

    @property
    def landed_unit_cost(self):
        return (
            self.supplier_unit_cost
            + self.freight_unit
            + self.customs_unit
            + self.tax_unit
            + self.other_cost_unit
        ).quantize(FOUR_PLACES, rounding=ROUND_HALF_UP)

    @property
    def selling_unit_price(self):
        price = self.landed_unit_cost * (Decimal("1") + self.markup_percent / Decimal("100"))
        return max(Decimal("0"), price - self.discount_unit).quantize(FOUR_PLACES, rounding=ROUND_HALF_UP)

    @property
    def line_total(self):
        return (self.selling_unit_price * self.quantity).quantize(FOUR_PLACES, rounding=ROUND_HALF_UP)

    def __str__(self):
        return f"{self.proposal} / line {self.tender_item.line_number}"


class TechnicalProposal(AuditedModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PENDING_APPROVAL = "pending_approval", "Pending approval"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        LOCKED = "locked", "Locked"
        SUBMITTED = "submitted", "Submitted"
        ARCHIVED = "archived", "Archived"

    tender = models.ForeignKey(Tender, on_delete=models.PROTECT, related_name="technical_proposals")
    version = models.PositiveIntegerField()
    revision_reason = models.CharField(max_length=500)
    scope_of_supply = models.TextField()
    assumptions = models.TextField(blank=True)
    exclusions = models.TextField(blank=True)
    deviations_summary = models.TextField(blank=True)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.DRAFT)
    approval = models.OneToOneField(
        ApprovalInstance, null=True, blank=True, on_delete=models.PROTECT, related_name="technical_proposal"
    )

    class Meta:
        ordering = ["tender__number", "-version"]
        constraints = [
            models.UniqueConstraint(fields=["tender", "version"], name="uniq_technical_proposal_version")
        ]
        permissions = [("lock_technical_proposal", "Can lock approved technical proposals")]

    def __str__(self):
        return f"{self.tender.number} technical v{self.version}"


class ComplianceItem(AuditedModel):
    class ComplianceStatus(models.TextChoices):
        COMPLIANT = "compliant", "Compliant"
        PARTIALLY_COMPLIANT = "partially_compliant", "Partially compliant"
        NON_COMPLIANT = "non_compliant", "Non-compliant"
        NOT_APPLICABLE = "not_applicable", "Not applicable"

    proposal = models.ForeignKey(TechnicalProposal, on_delete=models.CASCADE, related_name="compliance_items")
    tender_item = models.ForeignKey(TenderItem, on_delete=models.PROTECT)
    requirement_snapshot = models.TextField()
    response = models.TextField()
    compliance_status = models.CharField(max_length=24, choices=ComplianceStatus.choices)
    deviation = models.TextField(blank=True)
    evidence_reference = models.TextField(blank=True)

    class Meta:
        ordering = ["tender_item__line_number"]
        constraints = [
            models.UniqueConstraint(fields=["proposal", "tender_item"], name="uniq_technical_tender_item")
        ]

    def __str__(self):
        return f"{self.proposal} / line {self.tender_item.line_number}"


class ProposalGenerationJob(AuditedModel):
    class ProposalType(models.TextChoices):
        COMMERCIAL = "commercial", "Commercial"
        TECHNICAL = "technical", "Technical"

    class Status(models.TextChoices):
        QUEUED = "queued", "Queued"
        RUNNING = "running", "Running"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    proposal_type = models.CharField(max_length=16, choices=ProposalType.choices)
    proposal_id = models.UUIDField()
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.QUEUED)
    idempotency_key = models.UUIDField(default=uuid.uuid4, unique=True)
    output_document_version_id = models.UUIDField(null=True, blank=True)
    manifest = models.JSONField(default=dict, blank=True)
    error_message = models.TextField(blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["proposal_type", "proposal_id", "status"])]

    def __str__(self):
        return f"{self.proposal_type} {self.proposal_id} - {self.status}"
