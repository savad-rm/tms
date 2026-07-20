from django.contrib.auth.models import Group
from django.db import transaction
from rest_framework import serializers

from apps.identity.models import User

from .models import (
    ApprovalDecision,
    ApprovalInstance,
    ApprovalStepInstance,
    ApprovalWorkflow,
    ApprovalWorkflowStep,
)


class WorkflowStepInputSerializer(serializers.Serializer):
    sequence = serializers.IntegerField(min_value=1)
    name = serializers.CharField(max_length=160)
    assignee_group = serializers.PrimaryKeyRelatedField(
        queryset=Group.objects.all(), allow_null=True, required=False
    )
    assignee_user = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(), allow_null=True, required=False
    )
    required_permission = serializers.CharField(max_length=160, allow_blank=True, required=False)
    sla_hours = serializers.IntegerField(min_value=1, max_value=8760, default=48)

    def validate(self, attrs):
        if not any(
            [attrs.get("assignee_group"), attrs.get("assignee_user"), attrs.get("required_permission")]
        ):
            raise serializers.ValidationError("Provide at least one assignee rule.")
        return attrs


class WorkflowStepSerializer(serializers.ModelSerializer):
    group_name = serializers.CharField(source="assignee_group.name", read_only=True)
    user_name = serializers.CharField(source="assignee_user.display_name", read_only=True)

    class Meta:
        model = ApprovalWorkflowStep
        fields = [
            "id",
            "sequence",
            "name",
            "assignee_group",
            "group_name",
            "assignee_user",
            "user_name",
            "required_permission",
            "sla_hours",
        ]


class WorkflowSerializer(serializers.ModelSerializer):
    steps = WorkflowStepInputSerializer(many=True, write_only=True, required=False)
    step_details = WorkflowStepSerializer(source="steps", many=True, read_only=True)

    class Meta:
        model = ApprovalWorkflow
        fields = [
            "id",
            "code",
            "name",
            "entity_type",
            "version",
            "is_active",
            "allow_self_approval",
            "description",
            "steps",
            "step_details",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "is_active", "step_details", "created_at", "updated_at"]

    def create(self, validated_data):
        steps = validated_data.pop("steps", [])
        workflow = ApprovalWorkflow.objects.create(
            **validated_data,
            created_by=self.context["request"].user,
            updated_by=self.context["request"].user,
        )
        ApprovalWorkflowStep.objects.bulk_create(
            [ApprovalWorkflowStep(workflow=workflow, **step) for step in steps]
        )
        return workflow

    @transaction.atomic
    def update(self, instance, validated_data):
        steps = validated_data.pop("steps", None)
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.updated_by = self.context["request"].user
        instance.save()
        if steps is not None:
            instance.steps.all().delete()
            ApprovalWorkflowStep.objects.bulk_create(
                [ApprovalWorkflowStep(workflow=instance, **step) for step in steps]
            )
        return instance


class ApprovalStepInstanceSerializer(serializers.ModelSerializer):
    assigned_group_name = serializers.CharField(source="assigned_group.name", read_only=True)
    assigned_user_name = serializers.CharField(source="assigned_user.display_name", read_only=True)
    decided_by_name = serializers.CharField(source="decided_by.display_name", read_only=True)

    class Meta:
        model = ApprovalStepInstance
        fields = [
            "id",
            "sequence",
            "name_snapshot",
            "assigned_group",
            "assigned_group_name",
            "assigned_user",
            "assigned_user_name",
            "required_permission",
            "status",
            "activated_at",
            "due_at",
            "decided_by",
            "decided_by_name",
            "decided_at",
            "comment",
        ]


class ApprovalInstanceSerializer(serializers.ModelSerializer):
    steps = ApprovalStepInstanceSerializer(many=True, read_only=True)
    requested_by_name = serializers.CharField(source="requested_by.display_name", read_only=True)

    class Meta:
        model = ApprovalInstance
        fields = [
            "id",
            "workflow",
            "entity_type",
            "entity_id",
            "title_snapshot",
            "requested_by",
            "requested_by_name",
            "requested_at",
            "status",
            "current_sequence",
            "completed_at",
            "steps",
        ]


class ApprovalDecisionSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=ApprovalDecision.Decision.choices)
    comment = serializers.CharField(required=False, allow_blank=True, max_length=4000)
    idempotency_key = serializers.CharField(max_length=100)
