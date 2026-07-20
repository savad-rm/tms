from rest_framework import serializers

from .models import Document, DocumentVersion
from .services import add_document_version


class DocumentVersionSerializer(serializers.ModelSerializer):
    uploaded_by_name = serializers.CharField(source="uploaded_by.display_name", read_only=True)

    class Meta:
        model = DocumentVersion
        fields = [
            "id",
            "version_number",
            "original_name",
            "mime_type",
            "size_bytes",
            "checksum_sha256",
            "uploaded_by",
            "uploaded_by_name",
            "uploaded_at",
            "scan_status",
            "scan_detail",
            "is_published",
            "published_at",
        ]


class DocumentSerializer(serializers.ModelSerializer):
    tender_number = serializers.CharField(source="tender.number", read_only=True)
    versions = DocumentVersionSerializer(many=True, read_only=True)

    class Meta:
        model = Document
        fields = [
            "id",
            "tender",
            "tender_number",
            "module",
            "category",
            "display_name",
            "description",
            "sensitivity",
            "status",
            "current_version",
            "versions",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "status", "current_version", "versions", "created_at", "updated_at"]


class DocumentUploadSerializer(serializers.Serializer):
    file = serializers.FileField()
    publish = serializers.BooleanField(required=False, default=False)

    def create(self, validated_data):
        return add_document_version(
            document=self.context["document"],
            upload=validated_data["file"],
            actor=self.context["request"].user,
            publish=validated_data["publish"],
        )


class ScanResultSerializer(serializers.Serializer):
    clean = serializers.BooleanField()
    detail = serializers.CharField(required=False, allow_blank=True, max_length=500)
