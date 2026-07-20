from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from rest_framework.test import APIClient

from apps.approvals.models import ApprovalDecision, ApprovalWorkflow, ApprovalWorkflowStep
from apps.approvals.services import publish_workflow
from apps.customers.models import Customer
from apps.identity.models import User
from apps.products.models import Product, ProductCategory
from apps.proposals.models import CommercialProposal, ComplianceItem, TechnicalProposal
from apps.proposals.services import (
    create_commercial_proposal,
    create_technical_proposal,
    decide_proposal,
    lock_proposal,
    submit_proposal_for_approval,
)
from apps.tenders.models import Tender, TenderItem


@pytest.fixture
def proposal_context(db):
    author = User.objects.create_superuser(
        email="author@example.com", password="test-password", display_name="Proposal Author"
    )
    approver = User.objects.create_user(
        email="approver@example.com", password="test-password", display_name="Proposal Approver"
    )
    customer = Customer.objects.create(code="CUS-PROP", legal_name="Proposal Customer", status="active")
    category = ProductCategory.objects.create(code="PROP", name="Proposal products")
    product = Product.objects.create(
        sku="PROP-001", name="Infusion pump", category=category, unit_of_measure="each", status="active"
    )
    tender = Tender.objects.create(
        number="TND-2026-PROP1",
        title="Infusion pump tender",
        customer=customer,
        source="portal",
        department="Sales",
        category="Medical",
        submission_deadline=timezone.now() + timedelta(days=30),
        owner=author,
    )
    item = TenderItem.objects.create(
        tender=tender,
        line_number=1,
        product=product,
        description="Volumetric infusion pump",
        specification="Flow accuracy within approved tolerance",
        quantity=Decimal("10"),
        unit_of_measure="each",
        status=TenderItem.Status.APPROVED,
    )
    workflow = ApprovalWorkflow.objects.create(
        code="proposal-test",
        name="Proposal approval",
        entity_type=ApprovalWorkflow.EntityType.COMMERCIAL_PROPOSAL,
        version=1,
        created_by=author,
        updated_by=author,
    )
    ApprovalWorkflowStep.objects.create(
        workflow=workflow, sequence=1, name="Management", assignee_user=approver
    )
    workflow = publish_workflow(workflow=workflow, actor=author)
    return author, approver, tender, item, workflow


@pytest.mark.django_db
def test_commercial_calculation_approval_and_lock(proposal_context):
    author, approver, tender, item, workflow = proposal_context
    proposal = create_commercial_proposal(
        actor=author,
        data={
            "tender": tender,
            "revision_reason": "Initial commercial offer",
            "currency": "USD",
        },
        line_data=[
            {
                "tender_item": item,
                "supplier_unit_cost": Decimal("100"),
                "freight_unit": Decimal("10"),
                "customs_unit": Decimal("5"),
                "tax_unit": Decimal("5"),
                "markup_percent": Decimal("25"),
                "discount_unit": Decimal("2"),
                "manual_override_reason": "Approved budgetary pricing source",
            }
        ],
    )
    line = proposal.lines.get()
    assert line.landed_unit_cost == Decimal("120.0000")
    assert line.selling_unit_price == Decimal("148.0000")
    assert proposal.total_amount == Decimal("1480.0000")

    proposal = submit_proposal_for_approval(
        proposal=proposal,
        proposal_type="commercial",
        workflow=workflow,
        actor=author,
    )
    proposal = decide_proposal(
        proposal=proposal,
        actor=approver,
        decision=ApprovalDecision.Decision.APPROVE,
        comment="Commercial offer approved",
        idempotency_key="proposal-approval-1",
    )
    assert proposal.status == CommercialProposal.Status.APPROVED
    proposal = lock_proposal(proposal=proposal, actor=author)
    assert proposal.status == CommercialProposal.Status.LOCKED


@pytest.mark.django_db
def test_non_compliance_requires_deviation(proposal_context):
    author, _, tender, item, _ = proposal_context
    with pytest.raises(ValidationError):
        create_technical_proposal(
            actor=author,
            data={
                "tender": tender,
                "revision_reason": "Initial technical response",
                "scope_of_supply": "Supply and commissioning",
            },
            compliance_data=[
                {
                    "tender_item": item,
                    "response": "Alternative tolerance offered",
                    "compliance_status": ComplianceItem.ComplianceStatus.PARTIALLY_COMPLIANT,
                    "deviation": "",
                }
            ],
        )
    assert TechnicalProposal.objects.count() == 0


@pytest.mark.django_db
def test_assigned_approver_can_decide_via_api_without_create_permission(proposal_context):
    author, approver, tender, item, workflow = proposal_context
    proposal = create_commercial_proposal(
        actor=author,
        data={
            "tender": tender,
            "revision_reason": "API approval test",
            "currency": "USD",
        },
        line_data=[
            {
                "tender_item": item,
                "supplier_unit_cost": Decimal("100"),
                "manual_override_reason": "Approved test input",
            }
        ],
    )
    proposal = submit_proposal_for_approval(
        proposal=proposal,
        proposal_type="commercial",
        workflow=workflow,
        actor=author,
    )
    client = APIClient()
    client.force_authenticate(approver)
    payload = {
        "decision": "approve",
        "comment": "Approved through inbox",
        "idempotency_key": "api-proposal-decision",
    }
    first = client.post(
        f"/api/v1/proposals/commercial/{proposal.id}/decide-approval/", payload, format="json"
    )
    assert first.status_code == 200
    assert first.data["status"] == CommercialProposal.Status.APPROVED
    retry = client.post(
        f"/api/v1/proposals/commercial/{proposal.id}/decide-approval/", payload, format="json"
    )
    assert retry.status_code == 200
    assert retry.data["status"] == CommercialProposal.Status.APPROVED
