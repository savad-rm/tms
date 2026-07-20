from django.db import transaction
from django.db.models import Max
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.approvals.models import ApprovalDecision, ApprovalInstance, ApprovalWorkflow
from apps.approvals.services import decide_approval, start_approval
from apps.audit.services import record_event
from apps.rfqs.models import Quotation
from apps.tenders.models import TenderItem

from .models import (
    CommercialProposal,
    CommercialProposalLine,
    ComplianceItem,
    TechnicalProposal,
)


@transaction.atomic
def create_commercial_proposal(*, actor, data, line_data):
    tender = data["tender"]
    if not line_data:
        raise ValidationError({"lines": "At least one commercial line is required."})
    version = (
        CommercialProposal.objects.filter(tender=tender).aggregate(value=Max("version"))["value"] or 0
    ) + 1
    proposal = CommercialProposal.objects.create(**data, version=version, created_by=actor, updated_by=actor)
    lines = []
    seen = set()
    for item in line_data:
        tender_item = item["tender_item"]
        if tender_item.pk in seen or tender_item.tender_id != tender.pk:
            raise ValidationError({"lines": "Each line must uniquely belong to the proposal tender."})
        if tender_item.status != TenderItem.Status.APPROVED:
            raise ValidationError({"lines": "Commercial proposal items must be approved tender items."})
        source = item.get("source_quotation_line")
        if source:
            if (
                source.rfq_item.tender_item_id != tender_item.id
                or source.quotation.status != Quotation.Status.SELECTED
            ):
                raise ValidationError({"lines": "Pricing sources must be selected quotation lines."})
            item.setdefault("supplier_unit_cost", source.unit_price or 0)
        elif not actor.has_perm("proposals.override_proposal_price"):
            raise PermissionDenied("Manual proposal pricing requires override permission.")
        elif not item.get("manual_override_reason", "").strip():
            raise ValidationError({"lines": "Manual pricing requires an override reason."})
        seen.add(tender_item.pk)
        lines.append(
            CommercialProposalLine(
                proposal=proposal,
                description_snapshot=tender_item.description,
                quantity=item.pop("quantity", tender_item.quantity),
                unit_of_measure_snapshot=tender_item.unit_of_measure,
                created_by=actor,
                updated_by=actor,
                **item,
            )
        )
    CommercialProposalLine.objects.bulk_create(lines)
    record_event(actor=actor, action="commercial_proposal.version_created", entity=proposal)
    return proposal


@transaction.atomic
def create_technical_proposal(*, actor, data, compliance_data):
    tender = data["tender"]
    if not compliance_data:
        raise ValidationError({"compliance_items": "At least one compliance item is required."})
    version = (
        TechnicalProposal.objects.filter(tender=tender).aggregate(value=Max("version"))["value"] or 0
    ) + 1
    proposal = TechnicalProposal.objects.create(**data, version=version, created_by=actor, updated_by=actor)
    lines = []
    seen = set()
    for item in compliance_data:
        tender_item = item["tender_item"]
        if tender_item.pk in seen or tender_item.tender_id != tender.pk:
            raise ValidationError(
                {"compliance_items": "Each item must uniquely belong to the proposal tender."}
            )
        if (
            item["compliance_status"]
            in {
                ComplianceItem.ComplianceStatus.NON_COMPLIANT,
                ComplianceItem.ComplianceStatus.PARTIALLY_COMPLIANT,
            }
            and not item.get("deviation", "").strip()
        ):
            raise ValidationError({"compliance_items": "Partial or non-compliance requires a deviation."})
        seen.add(tender_item.pk)
        lines.append(
            ComplianceItem(
                proposal=proposal,
                requirement_snapshot=tender_item.specification or tender_item.description,
                created_by=actor,
                updated_by=actor,
                **item,
            )
        )
    ComplianceItem.objects.bulk_create(lines)
    record_event(actor=actor, action="technical_proposal.version_created", entity=proposal)
    return proposal


@transaction.atomic
def submit_proposal_for_approval(*, proposal, proposal_type, workflow, actor):
    model = type(proposal)
    locked = model.objects.select_for_update().get(pk=proposal.pk)
    if locked.status not in {model.Status.DRAFT, model.Status.REJECTED}:
        raise ValidationError({"status": "Only a draft or rejected proposal can enter approval."})
    entity_type = (
        ApprovalWorkflow.EntityType.COMMERCIAL_PROPOSAL
        if proposal_type == "commercial"
        else ApprovalWorkflow.EntityType.TECHNICAL_PROPOSAL
    )
    instance = start_approval(
        workflow=workflow,
        entity_type=entity_type,
        entity_id=locked.pk,
        title=str(locked),
        actor=actor,
    )
    locked.approval = instance
    locked.status = model.Status.PENDING_APPROVAL
    locked.updated_by = actor
    locked.save(update_fields=["approval", "status", "updated_by", "updated_at"])
    record_event(actor=actor, action=f"{proposal_type}_proposal.approval_requested", entity=locked)
    return locked


@transaction.atomic
def decide_proposal(*, proposal, actor, decision, comment, idempotency_key):
    model = type(proposal)
    locked = model.objects.select_for_update().select_related("approval").get(pk=proposal.pk)
    existing = ApprovalDecision.objects.filter(idempotency_key=idempotency_key).first()
    if not locked.approval_id or (locked.status != model.Status.PENDING_APPROVAL and existing is None):
        raise ValidationError({"status": "Proposal is not awaiting approval."})
    instance = decide_approval(
        instance=locked.approval,
        actor=actor,
        decision=decision,
        comment=comment,
        idempotency_key=idempotency_key,
    )
    if instance.status == ApprovalInstance.Status.APPROVED:
        locked.status = model.Status.APPROVED
    elif instance.status == ApprovalInstance.Status.REJECTED:
        locked.status = model.Status.REJECTED
    locked.updated_by = actor
    locked.save(update_fields=["status", "updated_by", "updated_at"])
    return locked


@transaction.atomic
def lock_proposal(*, proposal, actor):
    model = type(proposal)
    locked = model.objects.select_for_update().get(pk=proposal.pk)
    if locked.status != model.Status.APPROVED:
        raise ValidationError({"status": "Only an approved proposal can be locked."})
    permission = (
        "proposals.lock_commercial_proposal"
        if isinstance(locked, CommercialProposal)
        else "proposals.lock_technical_proposal"
    )
    if not actor.has_perm(permission):
        raise PermissionDenied("Proposal lock permission is required.")
    locked.status = model.Status.LOCKED
    locked.updated_by = actor
    locked.save(update_fields=["status", "updated_by", "updated_at"])
    record_event(actor=actor, action="proposal.locked", entity=locked)
    return locked
