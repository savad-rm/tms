from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models

from apps.common.models import AuditedModel
from apps.documents.models import DocumentVersion
from apps.suppliers.models import Supplier
from apps.tenders.models import Tender, TenderItem

POSITIVE_QUANTITY = MinValueValidator(Decimal("0.0001"))
NONNEGATIVE_MONEY = MinValueValidator(Decimal("0"))
CURRENCY = RegexValidator(r"^[A-Z]{3}$", "Use a three-letter uppercase currency code.")


class CustomerOrder(AuditedModel):
    class Status(models.TextChoices):
        REGISTERED = "registered", "Registered"
        ACTIVE = "active", "Active"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    number = models.CharField(max_length=32, unique=True, editable=False)
    tender = models.ForeignKey(Tender, on_delete=models.PROTECT, related_name="customer_orders")
    customer_po_number = models.CharField(max_length=120)
    order_date = models.DateField()
    currency = models.CharField(max_length=3, validators=[CURRENCY])
    delivery_terms = models.TextField(blank=True)
    payment_terms = models.TextField(blank=True)
    requested_delivery_date = models.DateField(null=True, blank=True)
    evidence_document_version = models.ForeignKey(
        DocumentVersion, null=True, blank=True, on_delete=models.PROTECT, related_name="customer_orders"
    )
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.REGISTERED)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["tender", "customer_po_number"], name="uniq_customer_po_per_tender"
            )
        ]
        permissions = [
            ("activate_customer_order", "Can validate and activate customer orders"),
            ("complete_customer_order", "Can complete customer orders"),
        ]

    @property
    def total_amount(self) -> Decimal:
        return sum((line.line_total for line in self.lines.all()), Decimal("0"))


class CustomerOrderLine(AuditedModel):
    order = models.ForeignKey(CustomerOrder, on_delete=models.PROTECT, related_name="lines")
    tender_item = models.ForeignKey(TenderItem, on_delete=models.PROTECT, related_name="customer_order_lines")
    line_number = models.PositiveIntegerField()
    description_snapshot = models.TextField()
    quantity = models.DecimalField(max_digits=18, decimal_places=4, validators=[POSITIVE_QUANTITY])
    unit_of_measure_snapshot = models.CharField(max_length=32)
    unit_price = models.DecimalField(max_digits=18, decimal_places=4, validators=[NONNEGATIVE_MONEY])

    class Meta:
        ordering = ["line_number"]
        constraints = [
            models.UniqueConstraint(fields=["order", "line_number"], name="uniq_customer_order_line"),
            models.UniqueConstraint(fields=["order", "tender_item"], name="uniq_customer_order_item"),
        ]

    @property
    def line_total(self) -> Decimal:
        return self.quantity * self.unit_price


class SupplierOrder(AuditedModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        APPROVED = "approved", "Approved"
        ISSUED = "issued", "Issued"
        ACKNOWLEDGED = "acknowledged", "Supplier acknowledged"
        PARTIALLY_DELIVERED = "partially_delivered", "Partially delivered"
        FULLY_DELIVERED = "fully_delivered", "Fully delivered"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    number = models.CharField(max_length=32, unique=True, editable=False)
    customer_order = models.ForeignKey(
        CustomerOrder, on_delete=models.PROTECT, related_name="supplier_orders"
    )
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name="purchase_orders")
    currency = models.CharField(max_length=3, validators=[CURRENCY])
    payment_terms = models.TextField(blank=True)
    delivery_terms = models.TextField(blank=True)
    expected_delivery_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.DRAFT)
    approved_at = models.DateTimeField(null=True, blank=True)
    issued_at = models.DateTimeField(null=True, blank=True)
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    supplier_acknowledgement_reference = models.CharField(max_length=160, blank=True)

    class Meta:
        ordering = ["-created_at"]
        permissions = [
            ("approve_supplier_order", "Can approve supplier purchase orders"),
            ("issue_supplier_order", "Can issue supplier purchase orders"),
            ("acknowledge_supplier_order", "Can record supplier order acknowledgement"),
            ("complete_supplier_order", "Can complete supplier purchase orders"),
        ]


class SupplierOrderLine(AuditedModel):
    order = models.ForeignKey(SupplierOrder, on_delete=models.PROTECT, related_name="lines")
    customer_order_line = models.ForeignKey(
        CustomerOrderLine, on_delete=models.PROTECT, related_name="supplier_order_lines"
    )
    line_number = models.PositiveIntegerField()
    quantity = models.DecimalField(max_digits=18, decimal_places=4, validators=[POSITIVE_QUANTITY])
    unit_price = models.DecimalField(max_digits=18, decimal_places=4, validators=[NONNEGATIVE_MONEY])

    class Meta:
        ordering = ["line_number"]
        constraints = [
            models.UniqueConstraint(fields=["order", "line_number"], name="uniq_supplier_order_line"),
            models.UniqueConstraint(
                fields=["order", "customer_order_line"], name="uniq_supplier_order_customer_line"
            ),
        ]


class Shipment(AuditedModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PLANNED = "planned", "Planned"
        READY = "ready", "Ready for dispatch"
        DISPATCHED = "dispatched", "Dispatched"
        IN_TRANSIT = "in_transit", "In transit"
        DELIVERED = "delivered", "Delivered"
        INSPECTED = "inspected", "Inspected"
        ACCEPTED = "accepted", "Accepted"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    class InspectionResult(models.TextChoices):
        ACCEPTED = "accepted", "Accepted"
        REJECTED = "rejected", "Rejected"
        CONDITIONAL = "conditional", "Conditionally accepted"

    number = models.CharField(max_length=32, unique=True, editable=False)
    supplier_order = models.ForeignKey(SupplierOrder, on_delete=models.PROTECT, related_name="shipments")
    carrier = models.CharField(max_length=160, blank=True)
    tracking_number = models.CharField(max_length=160, blank=True)
    container_number = models.CharField(max_length=80, blank=True)
    packing_reference = models.CharField(max_length=160, blank=True)
    customs_status = models.CharField(max_length=80, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT)
    dispatched_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    inspected_at = models.DateTimeField(null=True, blank=True)
    proof_of_delivery = models.ForeignKey(
        DocumentVersion, null=True, blank=True, on_delete=models.PROTECT, related_name="shipment_pods"
    )
    inspection_result = models.CharField(max_length=16, choices=InspectionResult.choices, blank=True)
    inspection_notes = models.TextField(blank=True)
    exception_notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        permissions = [
            ("transition_shipment", "Can transition shipment milestones"),
            ("inspect_shipment", "Can inspect delivered shipments"),
        ]


class ShipmentLine(AuditedModel):
    shipment = models.ForeignKey(Shipment, on_delete=models.PROTECT, related_name="lines")
    supplier_order_line = models.ForeignKey(
        SupplierOrderLine, on_delete=models.PROTECT, related_name="shipment_lines"
    )
    quantity = models.DecimalField(max_digits=18, decimal_places=4, validators=[POSITIVE_QUANTITY])

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["shipment", "supplier_order_line"], name="uniq_shipment_supplier_line"
            )
        ]


class FulfillmentStatusHistory(models.Model):
    id = models.BigAutoField(primary_key=True)
    entity_type = models.CharField(max_length=32)
    entity_id = models.UUIDField()
    from_status = models.CharField(max_length=32)
    to_status = models.CharField(max_length=32)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    reason = models.TextField(blank=True)
    occurred_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-occurred_at"]
        indexes = [models.Index(fields=["entity_type", "entity_id", "occurred_at"])]


class InvoiceEvidence(AuditedModel):
    class Status(models.TextChoices):
        SUBMITTED = "submitted", "Submitted"
        ACKNOWLEDGED = "acknowledged", "Acknowledged"
        PAID = "paid", "Paid"
        VOIDED = "voided", "Voided"

    customer_order = models.ForeignKey(
        CustomerOrder, on_delete=models.PROTECT, related_name="invoice_evidence"
    )
    external_invoice_number = models.CharField(max_length=120)
    amount = models.DecimalField(max_digits=18, decimal_places=2, validators=[POSITIVE_QUANTITY])
    currency = models.CharField(max_length=3, validators=[CURRENCY])
    submitted_at = models.DateTimeField()
    invoice_document = models.ForeignKey(
        DocumentVersion, on_delete=models.PROTECT, related_name="invoice_evidence"
    )
    acknowledgement_reference = models.CharField(max_length=160, blank=True)
    payment_reference = models.CharField(max_length=160, blank=True)
    payment_document = models.ForeignKey(
        DocumentVersion, null=True, blank=True, on_delete=models.PROTECT, related_name="payment_evidence"
    )
    paid_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.SUBMITTED)

    class Meta:
        ordering = ["-submitted_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["customer_order", "external_invoice_number"], name="uniq_invoice_per_order"
            )
        ]
        permissions = [
            ("acknowledge_invoice", "Can record invoice acknowledgement"),
            ("record_invoice_payment", "Can record invoice payment evidence"),
        ]


class TenderClosure(AuditedModel):
    tender = models.OneToOneField(Tender, on_delete=models.PROTECT, related_name="closure")
    closed_at = models.DateTimeField()
    reason = models.TextField()
    closed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="tender_closures"
    )
    verification_snapshot = models.JSONField(default=dict)

    class Meta:
        permissions = [("close_awarded_tender", "Can close an awarded tender")]
