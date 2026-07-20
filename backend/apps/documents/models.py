import uuid

from django.conf import settings
from django.db import models

from apps.common.models import AuditedModel
from apps.tenders.models import Tender


def document_upload_path(instance, filename):
    suffix = filename.rsplit(".", 1)[-1].lower() if "." in filename else "bin"
    return f"documents/{instance.document_id}/{instance.id}.{suffix}"


class Document(AuditedModel):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        ARCHIVED = "archived", "Archived"

    class Sensitivity(models.TextChoices):
        INTERNAL = "internal", "Internal"
        CUSTOMER = "customer", "Customer-facing"
        RESTRICTED = "restricted", "Restricted"

    tender = models.ForeignKey(Tender, on_delete=models.PROTECT, related_name="controlled_documents")
    module = models.CharField(max_length=80)
    category = models.CharField(max_length=100)
    display_name = models.CharField(max_length=240)
    description = models.TextField(blank=True)
    sensitivity = models.CharField(max_length=16, choices=Sensitivity.choices, default=Sensitivity.INTERNAL)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    current_version = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["display_name"]
        permissions = [
            ("download_document", "Can download controlled documents"),
            ("publish_document", "Can publish document versions"),
            ("archive_document", "Can archive controlled documents"),
            ("review_document_scan", "Can record document scan results"),
        ]
        indexes = [models.Index(fields=["tender", "module", "category"])]

    def __str__(self):
        return f"{self.tender.number} - {self.display_name}"


class DocumentVersion(models.Model):
    class ScanStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        CLEAN = "clean", "Clean"
        REJECTED = "rejected", "Rejected"
        NOT_REQUIRED = "not_required", "Not required"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    document = models.ForeignKey(Document, on_delete=models.PROTECT, related_name="versions")
    version_number = models.PositiveIntegerField()
    file = models.FileField(upload_to=document_upload_path, max_length=500)
    original_name = models.CharField(max_length=255)
    mime_type = models.CharField(max_length=160)
    size_bytes = models.PositiveBigIntegerField()
    checksum_sha256 = models.CharField(max_length=64)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    scan_status = models.CharField(max_length=16, choices=ScanStatus.choices)
    scan_detail = models.CharField(max_length=500, blank=True)
    is_published = models.BooleanField(default=False)
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-version_number"]
        constraints = [
            models.UniqueConstraint(fields=["document", "version_number"], name="uniq_document_version")
        ]

    def __str__(self):
        return f"{self.document} v{self.version_number}"
