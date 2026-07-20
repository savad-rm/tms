from datetime import timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.utils import timezone

from apps.customers.models import Customer
from apps.documents.models import Document, DocumentVersion
from apps.documents.services import add_document_version, publish_document_version, record_scan_result
from apps.identity.models import User
from apps.tenders.models import Tender


@pytest.mark.django_db
def test_document_version_checksum_scan_and_publish(tmp_path):
    user = User.objects.create_superuser(
        email="docs@example.com", password="test-password", display_name="Document Controller"
    )
    customer = Customer.objects.create(code="CUS-DOC", legal_name="Document Customer", status="active")
    tender = Tender.objects.create(
        number="TND-2026-DOC01",
        title="Document test tender",
        customer=customer,
        source="portal",
        department="Sales",
        category="Medical",
        submission_deadline=timezone.now() + timedelta(days=20),
        owner=user,
    )
    document = Document.objects.create(
        tender=tender,
        module="tender",
        category="source",
        display_name="Tender invitation",
        created_by=user,
        updated_by=user,
    )
    upload = SimpleUploadedFile("invitation.txt", b"controlled document bytes", "text/plain")
    with override_settings(MEDIA_ROOT=tmp_path, TMS_REQUIRE_MALWARE_SCAN=True):
        version = add_document_version(document=document, upload=upload, actor=user)
        assert version.scan_status == DocumentVersion.ScanStatus.PENDING
        assert len(version.checksum_sha256) == 64
        version = record_scan_result(version=version, actor=user, clean=True, detail="scanner clean")
        version = publish_document_version(version=version, actor=user)
        assert version.is_published is True
        assert version.file.read() == b"controlled document bytes"
