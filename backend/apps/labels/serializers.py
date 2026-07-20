from rest_framework import serializers

from .models import LabelPrintJob, LabelTemplate
from .services import queue_print_job, validate_template_definition


class LabelTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = LabelTemplate
        fields = "__all__"
        read_only_fields = [
            "id",
            "status",
            "published_at",
            "created_by",
            "updated_by",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        validate_template_definition(attrs)
        return attrs

    def create(self, validated_data):
        actor = self.context["request"].user
        return LabelTemplate.objects.create(**validated_data, created_by=actor, updated_by=actor)


class LabelPrintJobSerializer(serializers.ModelSerializer):
    template_name = serializers.CharField(source="template.name", read_only=True)

    class Meta:
        model = LabelPrintJob
        fields = "__all__"
        read_only_fields = [
            "id",
            "template_version_snapshot",
            "status",
            "renderer_profile",
            "output_checksum",
            "output_document_version_id",
            "created_by",
            "updated_by",
            "created_at",
            "updated_at",
        ]

    def create(self, validated_data):
        return queue_print_job(actor=self.context["request"].user, **validated_data)
