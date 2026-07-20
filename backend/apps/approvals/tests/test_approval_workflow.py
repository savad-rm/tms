import uuid

import pytest
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.approvals.models import ApprovalDecision, ApprovalInstance, ApprovalWorkflow, ApprovalWorkflowStep
from apps.approvals.services import decide_approval, publish_workflow, start_approval
from apps.identity.models import User


@pytest.fixture
def approval_context(db):
    requester = User.objects.create_user(
        email="requester@example.com", password="test-password", display_name="Requester"
    )
    first = User.objects.create_user(
        email="finance@example.com", password="test-password", display_name="Finance Approver"
    )
    second = User.objects.create_user(
        email="management@example.com", password="test-password", display_name="Management Approver"
    )
    workflow = ApprovalWorkflow.objects.create(
        code="commercial-standard",
        name="Commercial standard approval",
        entity_type=ApprovalWorkflow.EntityType.COMMERCIAL_PROPOSAL,
        version=1,
        created_by=requester,
        updated_by=requester,
    )
    ApprovalWorkflowStep.objects.create(workflow=workflow, sequence=1, name="Finance", assignee_user=first)
    ApprovalWorkflowStep.objects.create(
        workflow=workflow, sequence=2, name="Management", assignee_user=second
    )
    workflow = publish_workflow(workflow=workflow, actor=requester)
    instance = start_approval(
        workflow=workflow,
        entity_type=ApprovalWorkflow.EntityType.COMMERCIAL_PROPOSAL,
        entity_id=uuid.uuid4(),
        title="Commercial proposal v1",
        actor=requester,
    )
    return requester, first, second, instance


@pytest.mark.django_db
def test_sequential_approval_and_idempotent_retry(approval_context):
    _, first, second, instance = approval_context
    key = "finance-decision-1"
    instance = decide_approval(
        instance=instance,
        actor=first,
        decision=ApprovalDecision.Decision.APPROVE,
        comment="Costs verified",
        idempotency_key=key,
    )
    assert instance.status == ApprovalInstance.Status.IN_PROGRESS
    assert instance.current_sequence == 2
    retry = decide_approval(
        instance=instance,
        actor=first,
        decision=ApprovalDecision.Decision.APPROVE,
        comment="Costs verified",
        idempotency_key=key,
    )
    assert retry.id == instance.id
    completed = decide_approval(
        instance=instance,
        actor=second,
        decision=ApprovalDecision.Decision.APPROVE,
        comment="Approved",
        idempotency_key="management-decision-1",
    )
    assert completed.status == ApprovalInstance.Status.APPROVED
    assert completed.decisions.count() == 2


@pytest.mark.django_db
def test_rejection_comment_and_assignment_are_enforced(approval_context):
    requester, first, _, instance = approval_context
    with pytest.raises(PermissionDenied):
        decide_approval(
            instance=instance,
            actor=requester,
            decision=ApprovalDecision.Decision.APPROVE,
            comment="",
            idempotency_key="unauthorized",
        )
    with pytest.raises(ValidationError):
        decide_approval(
            instance=instance,
            actor=first,
            decision=ApprovalDecision.Decision.REJECT,
            comment="",
            idempotency_key="missing-comment",
        )
