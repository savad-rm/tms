from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.audit.services import record_event

from .models import (
    ApprovalDecision,
    ApprovalInstance,
    ApprovalStepInstance,
    ApprovalWorkflow,
)


@transaction.atomic
def publish_workflow(*, workflow, actor):
    locked = ApprovalWorkflow.objects.select_for_update().get(pk=workflow.pk)
    if not locked.steps.exists():
        raise ValidationError({"steps": "A workflow requires at least one step."})
    ApprovalWorkflow.objects.filter(code=locked.code, is_active=True).exclude(pk=locked.pk).update(
        is_active=False
    )
    locked.is_active = True
    locked.updated_by = actor
    locked.save(update_fields=["is_active", "updated_by", "updated_at"])
    record_event(actor=actor, action="approval.workflow_published", entity=locked)
    return locked


@transaction.atomic
def start_approval(*, workflow, entity_type, entity_id, title, actor):
    locked_workflow = (
        ApprovalWorkflow.objects.select_for_update().prefetch_related("steps").get(pk=workflow.pk)
    )
    if not locked_workflow.is_active or locked_workflow.entity_type != entity_type:
        raise ValidationError({"workflow": "Choose an active workflow for this entity type."})
    definitions = list(locked_workflow.steps.all())
    if not definitions:
        raise ValidationError({"workflow": "Workflow has no approval steps."})
    instance = ApprovalInstance.objects.create(
        workflow=locked_workflow,
        entity_type=entity_type,
        entity_id=entity_id,
        title_snapshot=title,
        requested_by=actor,
        created_by=actor,
        updated_by=actor,
    )
    step_instances = []
    for index, definition in enumerate(definitions):
        step = ApprovalStepInstance(
            instance=instance,
            sequence=definition.sequence,
            name_snapshot=definition.name,
            assigned_group=definition.assignee_group,
            assigned_user=definition.assignee_user,
            required_permission=definition.required_permission,
            status=(
                ApprovalStepInstance.Status.ACTIVE if index == 0 else ApprovalStepInstance.Status.PENDING
            ),
            created_by=actor,
            updated_by=actor,
        )
        if index == 0:
            step.activate(definition.sla_hours)
        step_instances.append(step)
    ApprovalStepInstance.objects.bulk_create(step_instances)
    instance.current_sequence = definitions[0].sequence
    instance.save(update_fields=["current_sequence", "updated_at"])
    record_event(actor=actor, action="approval.started", entity=instance)
    return instance


def _actor_can_decide(step, actor):
    if actor.is_superuser:
        return True
    if step.assigned_user_id and step.assigned_user_id != actor.id:
        return False
    if step.assigned_group_id and not actor.groups.filter(pk=step.assigned_group_id).exists():
        return False
    if step.required_permission and not actor.has_perm(step.required_permission):
        return False
    return bool(step.assigned_user_id or step.assigned_group_id or step.required_permission)


@transaction.atomic
def decide_approval(*, instance, actor, decision, comment, idempotency_key):
    existing = ApprovalDecision.objects.filter(idempotency_key=idempotency_key).first()
    if existing:
        if existing.actor_id != actor.id or existing.instance_id != instance.id:
            raise ValidationError({"idempotency_key": "This key was used for another decision."})
        return existing.instance
    locked = ApprovalInstance.objects.select_for_update().select_related("workflow").get(pk=instance.pk)
    if locked.status != ApprovalInstance.Status.IN_PROGRESS:
        raise ValidationError({"status": "This approval is already complete."})
    step = locked.steps.select_for_update().get(
        sequence=locked.current_sequence, status=ApprovalStepInstance.Status.ACTIVE
    )
    if not _actor_can_decide(step, actor):
        raise PermissionDenied("You are not assigned to this approval step.")
    if actor.id == locked.requested_by_id and not locked.workflow.allow_self_approval:
        raise PermissionDenied("Self-approval is not permitted by this workflow.")
    if decision == ApprovalDecision.Decision.REJECT and not comment.strip():
        raise ValidationError({"comment": "A rejection comment is required."})
    if decision not in ApprovalDecision.Decision.values:
        raise ValidationError({"decision": "Unsupported approval decision."})

    now = timezone.now()
    step.status = (
        ApprovalStepInstance.Status.APPROVED
        if decision == ApprovalDecision.Decision.APPROVE
        else ApprovalStepInstance.Status.REJECTED
    )
    step.decided_by = actor
    step.decided_at = now
    step.comment = comment
    step.updated_by = actor
    step.save(update_fields=["status", "decided_by", "decided_at", "comment", "updated_by", "updated_at"])
    ApprovalDecision.objects.create(
        instance=locked,
        step=step,
        actor=actor,
        decision=decision,
        comment=comment,
        idempotency_key=idempotency_key,
    )
    if decision == ApprovalDecision.Decision.REJECT:
        locked.status = ApprovalInstance.Status.REJECTED
        locked.completed_at = now
    else:
        next_step = (
            locked.steps.filter(status=ApprovalStepInstance.Status.PENDING).order_by("sequence").first()
        )
        if next_step:
            definition = locked.workflow.steps.get(sequence=next_step.sequence)
            next_step.activate(definition.sla_hours)
            next_step.updated_by = actor
            next_step.save(update_fields=["status", "activated_at", "due_at", "updated_by", "updated_at"])
            locked.current_sequence = next_step.sequence
        else:
            locked.status = ApprovalInstance.Status.APPROVED
            locked.completed_at = now
    locked.updated_by = actor
    locked.save(update_fields=["status", "current_sequence", "completed_at", "updated_by", "updated_at"])
    record_event(
        actor=actor,
        action=f"approval.{decision}",
        entity=locked,
        changes={"step": step.sequence, "comment": comment},
    )
    return locked
