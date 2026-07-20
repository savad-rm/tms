from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models

from apps.common.models import AuditedModel, TimeStampedModel
from apps.suppliers.models import Supplier
from apps.tenders.models import Tender, TenderItem

currency_validator = RegexValidator(r"^[A-Z]{3}$", "Use a three-letter uppercase currency code.")


class RfqSequence(models.Model):
    year = models.PositiveSmallIntegerField(primary_key=True)
    value = models.PositiveBigIntegerField(default=0)

    def __str__(self):
        return f"RFQ sequence {self.year}: {self.value}"


class Rfq(AuditedModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PENDING_APPROVAL = "pending_approval", "Pending approval"
        APPROVED = "approved", "Approved"
        ISSUED = "issued", "Issued"
        RESPONSE_COLLECTION = "response_collection", "Response collection"
        EVALUATION = "evaluation", "Evaluation"
        SUPPLIER_SELECTED = "supplier_selected", "Supplier selected"
        CLOSED = "closed", "Closed"
        CANCELLED = "cancelled", "Cancelled"
        ARCHIVED = "archived", "Archived"

    number = models.CharField(max_length=32, unique=True, editable=False)
    tender = models.ForeignKey(Tender, on_delete=models.PROTECT, related_name="rfqs")
    title = models.CharField(max_length=240)
    response_deadline = models.DateTimeField()
    requested_delivery_date = models.DateField(null=True, blank=True)
    delivery_location = models.CharField(max_length=240, blank=True)
    commercial_requirements = models.TextField(blank=True)
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.DRAFT)
    issued_at = models.DateTimeField(null=True, blank=True)
    version = models.PositiveIntegerField(default=1)

    class Meta:
        verbose_name = "RFQ"
        verbose_name_plural = "RFQs"
        ordering = ["response_deadline", "number"]
        permissions = [
            ("issue_rfq", "Can issue RFQs"),
            ("select_supplier", "Can select an RFQ supplier"),
        ]
        indexes = [models.Index(fields=["status", "response_deadline"])]

    def __str__(self):
        return f"{self.number} - {self.title}"


class RfqItem(AuditedModel):
    rfq = models.ForeignKey(Rfq, on_delete=models.CASCADE, related_name="items")
    tender_item = models.ForeignKey(TenderItem, on_delete=models.PROTECT, related_name="rfq_items")
    requested_quantity = models.DecimalField(
        max_digits=18,
        decimal_places=4,
        validators=[MinValueValidator(Decimal("0.0001"))],
    )
    specification_notes = models.TextField(blank=True)

    class Meta:
        ordering = ["tender_item__line_number"]
        constraints = [models.UniqueConstraint(fields=["rfq", "tender_item"], name="uniq_rfq_tender_item")]

    def __str__(self):
        return f"{self.rfq.number} / line {self.tender_item.line_number}"


class RfqInvitation(AuditedModel):
    class Status(models.TextChoices):
        PLANNED = "planned", "Planned"
        INVITED = "invited", "Invited"
        ACKNOWLEDGED = "acknowledged", "Acknowledged"
        RESPONDED = "responded", "Responded"
        DECLINED = "declined", "Declined"

    rfq = models.ForeignKey(Rfq, on_delete=models.CASCADE, related_name="invitations")
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name="rfq_invitations")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PLANNED)
    invited_at = models.DateTimeField(null=True, blank=True)
    responded_at = models.DateTimeField(null=True, blank=True)
    decline_reason = models.TextField(blank=True)

    class Meta:
        ordering = ["supplier__legal_name"]
        constraints = [
            models.UniqueConstraint(fields=["rfq", "supplier"], name="uniq_rfq_supplier_invitation")
        ]

    def __str__(self):
        return f"{self.rfq.number} / {self.supplier.code}"


class Quotation(AuditedModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        SUBMITTED = "submitted", "Submitted"
        SUPERSEDED = "superseded", "Superseded"
        SELECTED = "selected", "Selected"
        REJECTED = "rejected", "Rejected"
        WITHDRAWN = "withdrawn", "Withdrawn"

    rfq = models.ForeignKey(Rfq, on_delete=models.PROTECT, related_name="quotations")
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name="quotations")
    revision = models.PositiveIntegerField()
    supplier_reference = models.CharField(max_length=100, blank=True)
    currency = models.CharField(max_length=3, validators=[currency_validator])
    quotation_date = models.DateField()
    valid_until = models.DateField(null=True, blank=True)
    payment_terms = models.CharField(max_length=240, blank=True)
    delivery_terms = models.CharField(max_length=240, blank=True)
    warranty_terms = models.CharField(max_length=240, blank=True)
    freight_amount = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    discount_amount = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    tax_amount = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT)
    submitted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["supplier__legal_name", "-revision"]
        constraints = [
            models.UniqueConstraint(fields=["rfq", "supplier", "revision"], name="uniq_quote_revision")
        ]
        indexes = [models.Index(fields=["rfq", "supplier", "status"])]

    def __str__(self):
        return f"{self.rfq.number} / {self.supplier.code} / R{self.revision}"

    @property
    def line_subtotal(self):
        return sum((line.line_total for line in self.lines.all()), Decimal("0"))

    @property
    def total_amount(self):
        return self.line_subtotal + self.freight_amount + self.tax_amount - self.discount_amount


class QuotationLine(AuditedModel):
    quotation = models.ForeignKey(Quotation, on_delete=models.CASCADE, related_name="lines")
    rfq_item = models.ForeignKey(RfqItem, on_delete=models.PROTECT, related_name="quotation_lines")
    unit_price = models.DecimalField(max_digits=18, decimal_places=4, null=True, blank=True)
    offered_quantity = models.DecimalField(
        max_digits=18,
        decimal_places=4,
        validators=[MinValueValidator(Decimal("0.0001"))],
    )
    lead_time_days = models.PositiveIntegerField(null=True, blank=True)
    manufacturer = models.CharField(max_length=180, blank=True)
    brand = models.CharField(max_length=120, blank=True)
    model_number = models.CharField(max_length=120, blank=True)
    is_compliant = models.BooleanField(default=True)
    deviation = models.TextField(blank=True)
    no_quote_reason = models.TextField(blank=True)

    class Meta:
        ordering = ["rfq_item__tender_item__line_number"]
        constraints = [
            models.UniqueConstraint(fields=["quotation", "rfq_item"], name="uniq_quotation_rfq_item"),
            models.CheckConstraint(
                condition=models.Q(unit_price__isnull=False) | ~models.Q(no_quote_reason=""),
                name="quote_line_has_price_or_reason",
            ),
            models.CheckConstraint(
                condition=models.Q(unit_price__isnull=True) | models.Q(unit_price__gte=0),
                name="quote_line_nonnegative_price",
            ),
        ]

    @property
    def line_total(self):
        return (self.unit_price or Decimal("0")) * self.offered_quantity

    def __str__(self):
        return f"{self.quotation} / {self.rfq_item}"


class SupplierSelection(AuditedModel):
    rfq = models.OneToOneField(Rfq, on_delete=models.PROTECT, related_name="selection")
    quotation = models.OneToOneField(Quotation, on_delete=models.PROTECT, related_name="selection")
    rationale = models.TextField()
    selected_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.rfq.number} -> {self.quotation.supplier.code}"


class RfqStatusHistory(TimeStampedModel):
    rfq = models.ForeignKey(Rfq, on_delete=models.PROTECT, related_name="status_history")
    from_status = models.CharField(max_length=24)
    to_status = models.CharField(max_length=24)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    reason = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.rfq.number}: {self.from_status} -> {self.to_status}"
