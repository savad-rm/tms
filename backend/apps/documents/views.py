from django.http import FileResponse
from drf_spectacular.utils import extend_schema
from rest_framework import decorators, parsers, response, viewsets
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import DjangoModelPermissions

from apps.audit.services import record_event

from .models import Document, DocumentVersion
from .serializers import (
    DocumentSerializer,
    DocumentUploadSerializer,
    DocumentVersionSerializer,
    ScanResultSerializer,
)
from .services import publish_document_version, record_scan_result


class DocumentViewSet(viewsets.ModelViewSet):
    queryset = Document.objects.select_related("tender").prefetch_related("versions__uploaded_by")
    serializer_class = DocumentSerializer
    permission_classes = [DjangoModelPermissions]
    filterset_fields = ["tender", "module", "category", "status", "sensitivity"]
    search_fields = ["display_name", "description", "tender__number", "category"]
    ordering_fields = ["display_name", "category", "created_at", "updated_at"]

    def perform_create(self, serializer):
        document = serializer.save(created_by=self.request.user, updated_by=self.request.user)
        record_event(actor=self.request.user, action="document.created", entity=document)

    def perform_update(self, serializer):
        if serializer.instance.status == Document.Status.ARCHIVED:
            raise ValidationError({"status": "Archived documents are read-only."})
        document = serializer.save(updated_by=self.request.user)
        record_event(actor=self.request.user, action="document.metadata_updated", entity=document)

    def destroy(self, request, *args, **kwargs):
        raise ValidationError({"document": "Documents are archived, not deleted."})

    @extend_schema(request=DocumentUploadSerializer, responses={201: DocumentVersionSerializer})
    @decorators.action(
        detail=True,
        methods=["post"],
        parser_classes=[parsers.MultiPartParser, parsers.FormParser],
        url_path="versions",
    )
    def upload_version(self, request, pk=None):
        serializer = DocumentUploadSerializer(
            data=request.data, context={"request": request, "document": self.get_object()}
        )
        serializer.is_valid(raise_exception=True)
        version = serializer.save()
        return response.Response(DocumentVersionSerializer(version).data, status=201)

    @decorators.action(detail=True, methods=["post"])
    def archive(self, request, pk=None):
        if not request.user.has_perm("documents.archive_document"):
            raise PermissionDenied("Document archive permission is required.")
        document = self.get_object()
        document.status = Document.Status.ARCHIVED
        document.updated_by = request.user
        document.save(update_fields=["status", "updated_by", "updated_at"])
        record_event(actor=request.user, action="document.archived", entity=document)
        return response.Response(DocumentSerializer(document).data)


class DocumentVersionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = DocumentVersion.objects.select_related("document", "uploaded_by")
    serializer_class = DocumentVersionSerializer
    permission_classes = [DjangoModelPermissions]

    @decorators.action(detail=True, methods=["post"])
    def publish(self, request, pk=None):
        if not request.user.has_perm("documents.publish_document"):
            raise PermissionDenied("Document publish permission is required.")
        version = publish_document_version(version=self.get_object(), actor=request.user)
        return response.Response(DocumentVersionSerializer(version).data)

    @extend_schema(request=ScanResultSerializer, responses={200: DocumentVersionSerializer})
    @decorators.action(detail=True, methods=["post"], url_path="scan-result")
    def scan_result(self, request, pk=None):
        if not request.user.has_perm("documents.review_document_scan"):
            raise PermissionDenied("Document scan-review permission is required.")
        command = ScanResultSerializer(data=request.data)
        command.is_valid(raise_exception=True)
        version = record_scan_result(version=self.get_object(), actor=request.user, **command.validated_data)
        return response.Response(DocumentVersionSerializer(version).data)

    @decorators.action(detail=True, methods=["get"])
    def download(self, request, pk=None):
        if not request.user.has_perm("documents.download_document"):
            raise PermissionDenied("Document download permission is required.")
        version = self.get_object()
        if version.scan_status not in {
            DocumentVersion.ScanStatus.CLEAN,
            DocumentVersion.ScanStatus.NOT_REQUIRED,
        }:
            raise ValidationError({"scan_status": "This file is not cleared for download."})
        record_event(actor=request.user, action="document.downloaded", entity=version.document)
        return FileResponse(
            version.file.open("rb"),
            as_attachment=True,
            filename=version.original_name,
            content_type=version.mime_type,
        )
