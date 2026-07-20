from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models

from apps.common.models import AuditedModel


class LabelTemplate(AuditedModel):
    class LabelType(models.TextChoices):
        PRODUCT = "product", "Product"
        SAMPLE = "sample", "Sample"
        CARTON = "carton", "Carton"
        SHIPMENT = "shipment", "Shipment"
        TENDER = "tender", "Tender"
        BARCODE = "barcode", "Barcode"
        QR = "qr", "QR code"

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"
        RETIRED = "retired", "Retired"

    code = models.SlugField(max_length=80)
    name = models.CharField(max_length=160)
    label_type = models.CharField(max_length=16, choices=LabelType.choices)
    version = models.PositiveIntegerField()
    width_mm = models.DecimalField(
        max_digits=8, decimal_places=2, validators=[MinValueValidator(Decimal("1"))]
    )
    height_mm = models.DecimalField(
        max_digits=8, decimal_places=2, validators=[MinValueValidator(Decimal("1"))]
    )
    orientation = models.CharField(
        max_length=12, choices=[("portrait", "Portrait"), ("landscape", "Landscape")]
    )
    layout_definition = models.JSONField(default=dict)
    allowed_variables = models.JSONField(default=list)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT)
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["code", "-version"]
        constraints = [
            models.UniqueConstraint(fields=["code", "version"], name="uniq_label_template_version"),
            models.UniqueConstraint(
                fields=["code"], condition=models.Q(status="published"), name="uniq_published_label_template"
            ),
        ]
        permissions = [("publish_label_template", "Can publish label templates")]


class LabelPrintJob(AuditedModel):
    class Status(models.TextChoices):
        QUEUED = "queued", "Queued"
        AWAITING_RENDERER = "awaiting_renderer", "Awaiting renderer"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"
        VOIDED = "voided", "Voided"

    template = models.ForeignKey(LabelTemplate, on_delete=models.PROTECT, related_name="print_jobs")
    template_version_snapshot = models.PositiveIntegerField()
    source_type = models.CharField(max_length=40)
    source_id = models.UUIDField()
    source_version = models.CharField(max_length=40, blank=True)
    input_snapshot = models.JSONField(default=dict)
    copies = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.QUEUED)
    renderer_profile = models.CharField(max_length=120, blank=True)
    output_checksum = models.CharField(max_length=64, blank=True)
    output_document_version_id = models.UUIDField(null=True, blank=True)
    reprint_of = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.PROTECT, related_name="reprints"
    )
    reprint_reason = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        permissions = [
            ("print_label", "Can request label printing"),
            ("reprint_label", "Can request label reprints"),
        ]
        indexes = [models.Index(fields=["source_type", "source_id"])]
