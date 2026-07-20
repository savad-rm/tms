import hashlib

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.audit.services import record_event

from .models import Document, DocumentVersion


def _checksum(upload):
    digest = hashlib.sha256()
    for chunk in upload.chunks():
        digest.update(chunk)
    upload.seek(0)
    return digest.hexdigest()


@transaction.atomic
def add_document_version(*, document, upload, actor, publish=False):
    locked = Document.objects.select_for_update().get(pk=document.pk)
    if locked.status != Document.Status.ACTIVE:
        raise ValidationError({"document": "Archived documents are read-only."})
    if upload.size <= 0 or upload.size > settings.TMS_MAX_DOCUMENT_BYTES:
        raise ValidationError(
            {"file": f"File size must be between 1 and {settings.TMS_MAX_DOCUMENT_BYTES} bytes."}
        )
    version_number = locked.current_version + 1
    scan_status = (
        DocumentVersion.ScanStatus.PENDING
        if settings.TMS_REQUIRE_MALWARE_SCAN
        else DocumentVersion.ScanStatus.NOT_REQUIRED
    )
    if publish and scan_status == DocumentVersion.ScanStatus.PENDING:
        raise ValidationError({"publish": "A file cannot be published before malware scanning."})
    version = DocumentVersion.objects.create(
        document=locked,
        version_number=version_number,
        file=upload,
        original_name=upload.name[:255],
        mime_type=(getattr(upload, "content_type", "") or "application/octet-stream")[:160],
        size_bytes=upload.size,
        checksum_sha256=_checksum(upload),
        uploaded_by=actor,
        scan_status=scan_status,
        is_published=publish,
        published_at=timezone.now() if publish else None,
    )
    locked.current_version = version_number
    locked.updated_by = actor
    locked.save(update_fields=["current_version", "updated_by", "updated_at"])
    record_event(
        actor=actor,
        action="document.version_uploaded",
        entity=locked,
        changes={"version": version_number, "checksum": version.checksum_sha256},
    )
    return version


@transaction.atomic
def publish_document_version(*, version, actor):
    locked = DocumentVersion.objects.select_for_update().select_related("document").get(pk=version.pk)
    if locked.is_published:
        return locked
    if locked.scan_status not in {
        DocumentVersion.ScanStatus.CLEAN,
        DocumentVersion.ScanStatus.NOT_REQUIRED,
    }:
        raise ValidationError({"scan_status": "Only a safe scanned version can be published."})
    locked.is_published = True
    locked.published_at = timezone.now()
    locked.save(update_fields=["is_published", "published_at"])
    record_event(actor=actor, action="document.version_published", entity=locked.document)
    return locked


@transaction.atomic
def record_scan_result(*, version, actor, clean, detail=""):
    locked = DocumentVersion.objects.select_for_update().select_related("document").get(pk=version.pk)
    if locked.scan_status != DocumentVersion.ScanStatus.PENDING:
        raise ValidationError({"scan_status": "This version is not awaiting a scan result."})
    locked.scan_status = DocumentVersion.ScanStatus.CLEAN if clean else DocumentVersion.ScanStatus.REJECTED
    locked.scan_detail = detail[:500]
    locked.save(update_fields=["scan_status", "scan_detail"])
    record_event(
        actor=actor,
        action="document.scan_completed",
        entity=locked.document,
        changes={"version": locked.version_number, "result": locked.scan_status},
    )
    return locked
