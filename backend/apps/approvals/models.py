from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import Group
from django.db import models
from django.utils import timezone

from apps.common.models import AuditedModel, TimeStampedModel


class ApprovalWorkflow(AuditedModel):
    class EntityType(models.TextChoices):
        COMMERCIAL_PROPOSAL = "commercial_proposal", "Commercial proposal"
        TECHNICAL_PROPOSAL = "technical_proposal", "Technical proposal"
        DOCUMENT = "document", "Document"

    code = models.SlugField(max_length=80)
    name = models.CharField(max_length=180)
    entity_type = models.CharField(max_length=40, choices=EntityType.choices)
    version = models.PositiveIntegerField()
    is_active = models.BooleanField(default=False)
    allow_self_approval = models.BooleanField(default=False)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["code", "-version"]
        constraints = [
            models.UniqueConstraint(fields=["code", "version"], name="uniq_approval_workflow_version"),
            models.UniqueConstraint(
                fields=["code"], condition=models.Q(is_active=True), name="uniq_active_approval_workflow"
            ),
        ]
        permissions = [("publish_workflow", "Can publish approval workflow versions")]

    def __str__(self):
        return f"{self.code} v{self.version}"


class ApprovalWorkflowStep(TimeStampedModel):
    workflow = models.ForeignKey(ApprovalWorkflow, on_delete=models.CASCADE, related_name="steps")
    sequence = models.PositiveIntegerField()
    name = models.CharField(max_length=160)
    assignee_group = models.ForeignKey(Group, null=True, blank=True, on_delete=models.PROTECT)
    assignee_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT
    )
    required_permission = models.CharField(max_length=160, blank=True)
    sla_hours = models.PositiveIntegerField(default=48)

    class Meta:
        ordering = ["sequence"]
        constraints = [
            models.UniqueConstraint(fields=["workflow", "sequence"], name="uniq_workflow_step_sequence"),
            models.CheckConstraint(
                condition=(
                    models.Q(assignee_group__isnull=False)
                    | models.Q(assignee_user__isnull=False)
                    | ~models.Q(required_permission="")
                ),
                name="workflow_step_has_assignee_rule",
            ),
        ]

    def __str__(self):
        return f"{self.workflow} / {self.sequence}. {self.name}"


class ApprovalInstance(AuditedModel):
    class Status(models.TextChoices):
        IN_PROGRESS = "in_progress", "In progress"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        CANCELLED = "cancelled", "Cancelled"

    workflow = models.ForeignKey(ApprovalWorkflow, on_delete=models.PROTECT, related_name="instances")
    entity_type = models.CharField(max_length=40, choices=ApprovalWorkflow.EntityType.choices)
    entity_id = models.UUIDField()
    title_snapshot = models.CharField(max_length=300)
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="requested_approvals"
    )
    requested_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.IN_PROGRESS)
    current_sequence = models.PositiveIntegerField(default=1)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-requested_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["entity_type", "entity_id"],
                condition=models.Q(status="in_progress"),
                name="uniq_active_approval_per_entity",
            )
        ]
        indexes = [models.Index(fields=["entity_type", "entity_id", "status"])]

    def __str__(self):
        return f"{self.title_snapshot} - {self.status}"


class ApprovalStepInstance(AuditedModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACTIVE = "active", "Active"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        SKIPPED = "skipped", "Skipped"

    instance = models.ForeignKey(ApprovalInstance, on_delete=models.PROTECT, related_name="steps")
    sequence = models.PositiveIntegerField()
    name_snapshot = models.CharField(max_length=160)
    assigned_group = models.ForeignKey(Group, null=True, blank=True, on_delete=models.PROTECT)
    assigned_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="assigned_approval_steps",
    )
    required_permission = models.CharField(max_length=160, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    activated_at = models.DateTimeField(null=True, blank=True)
    due_at = models.DateTimeField(null=True, blank=True)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="approval_decisions_made",
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    comment = models.TextField(blank=True)

    class Meta:
        ordering = ["sequence"]
        constraints = [
            models.UniqueConstraint(fields=["instance", "sequence"], name="uniq_instance_step_sequence")
        ]

    def activate(self, sla_hours):
        self.status = self.Status.ACTIVE
        self.activated_at = timezone.now()
        self.due_at = self.activated_at + timedelta(hours=sla_hours)

    def __str__(self):
        return f"{self.instance} / {self.sequence}. {self.name_snapshot}"


class ApprovalDecision(TimeStampedModel):
    class Decision(models.TextChoices):
        APPROVE = "approve", "Approve"
        REJECT = "reject", "Reject"

    instance = models.ForeignKey(ApprovalInstance, on_delete=models.PROTECT, related_name="decisions")
    step = models.ForeignKey(ApprovalStepInstance, on_delete=models.PROTECT, related_name="decisions")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    decision = models.CharField(max_length=16, choices=Decision.choices)
    comment = models.TextField(blank=True)
    idempotency_key = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.instance_id} / {self.decision}"
