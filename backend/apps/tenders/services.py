from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.audit.services import record_event
from apps.customers.models import Customer

from .models import (
    NumberSequence,
    Tender,
    TenderOutcome,
    TenderOutcomeHistory,
    TenderStatusHistory,
    TenderSubmission,
)

ALLOWED_TRANSITIONS = {
    Tender.Status.DRAFT: {Tender.Status.OPEN, Tender.Status.CANCELLED},
    Tender.Status.OPEN: {Tender.Status.RFQ_PREPARATION, Tender.Status.CANCELLED},
    Tender.Status.RFQ_PREPARATION: {Tender.Status.RFQ_ISSUED, Tender.Status.CANCELLED},
    Tender.Status.RFQ_ISSUED: {Tender.Status.QUOTATION_COLLECTION, Tender.Status.CANCELLED},
    Tender.Status.QUOTATION_COLLECTION: {Tender.Status.COMMERCIAL_PROPOSAL, Tender.Status.CANCELLED},
    Tender.Status.COMMERCIAL_PROPOSAL: {Tender.Status.TECHNICAL_PROPOSAL, Tender.Status.CANCELLED},
    Tender.Status.TECHNICAL_PROPOSAL: {Tender.Status.INTERNAL_APPROVAL, Tender.Status.CANCELLED},
    Tender.Status.INTERNAL_APPROVAL: {Tender.Status.READY_FOR_SUBMISSION, Tender.Status.CANCELLED},
    Tender.Status.READY_FOR_SUBMISSION: {Tender.Status.SUBMITTED, Tender.Status.CANCELLED},
    Tender.Status.SUBMITTED: {Tender.Status.CLIENT_EVALUATION},
    Tender.Status.CLIENT_EVALUATION: {Tender.Status.AWARDED, Tender.Status.NOT_AWARDED},
    Tender.Status.NOT_AWARDED: {Tender.Status.CLOSED},
    Tender.Status.AWARDED: {Tender.Status.CLOSED},
    Tender.Status.CLOSED: {Tender.Status.ARCHIVED},
}


def _next_tender_number():
    year = timezone.localdate().year
    key = f"tender-{year}"
    sequence, _ = NumberSequence.objects.select_for_update().get_or_create(key=key)
    sequence.value += 1
    sequence.save(update_fields=["value"])
    return f"TND-{year}-{sequence.value:05d}"


@transaction.atomic
def create_tender(*, actor, validated_data):
    customer = validated_data["customer"]
    if customer.status != Customer.Status.ACTIVE:
        raise ValidationError({"customer": "Tender customer must be active."})
    if validated_data["submission_deadline"] <= timezone.now():
        raise ValidationError({"submission_deadline": "Submission deadline must be in the future."})
    tender = Tender.objects.create(
        **validated_data,
        number=_next_tender_number(),
        created_by=actor,
        updated_by=actor,
    )
    TenderStatusHistory.objects.create(
        tender=tender, from_status="", to_status=Tender.Status.DRAFT, actor=actor, reason="Tender registered"
    )
    record_event(actor=actor, action="tender.created", entity=tender)
    return tender


@transaction.atomic
def transition_tender(*, tender, actor, target_status, reason=""):
    locked = Tender.objects.select_for_update().get(pk=tender.pk)
    if target_status not in ALLOWED_TRANSITIONS.get(locked.status, set()):
        raise ValidationError(
            {"target_status": f"Cannot transition from {locked.status} to {target_status}."}
        )
    if target_status == Tender.Status.RFQ_ISSUED and not locked.items.filter(status="approved").exists():
        raise ValidationError({"target_status": "At least one approved item is required before RFQ issue."})
    if target_status == Tender.Status.NOT_AWARDED and not reason.strip():
        raise ValidationError({"reason": "A loss reason is required."})
    previous = locked.status
    locked.status = target_status
    locked.loss_reason = reason if target_status == Tender.Status.NOT_AWARDED else locked.loss_reason
    locked.version += 1
    locked.updated_by = actor
    locked.save(update_fields=["status", "loss_reason", "version", "updated_by", "updated_at"])
    TenderStatusHistory.objects.create(
        tender=locked, from_status=previous, to_status=target_status, actor=actor, reason=reason
    )
    record_event(
        actor=actor,
        action="tender.transitioned",
        entity=locked,
        changes={"from": previous, "to": target_status, "reason": reason},
    )
    return locked


@transaction.atomic
def submit_tender(
    *,
    tender,
    actor,
    commercial_proposal,
    technical_proposal,
    channel,
    acknowledgement_reference="",
    acknowledgement_received_at=None,
    notes="",
):
    from apps.documents.models import Document, DocumentVersion
    from apps.proposals.models import CommercialProposal, TechnicalProposal

    locked = Tender.objects.select_for_update().get(pk=tender.pk)
    if locked.status != Tender.Status.READY_FOR_SUBMISSION:
        raise ValidationError({"tender": "Tender must be ready for submission."})
    if (
        commercial_proposal.tender_id != locked.id
        or commercial_proposal.status != CommercialProposal.Status.LOCKED
    ):
        raise ValidationError({"commercial_proposal": "Select a locked commercial proposal for this tender."})
    if (
        technical_proposal.tender_id != locked.id
        or technical_proposal.status != TechnicalProposal.Status.LOCKED
    ):
        raise ValidationError({"technical_proposal": "Select a locked technical proposal for this tender."})
    published_documents = DocumentVersion.objects.filter(
        document__tender=locked,
        document__status=Document.Status.ACTIVE,
        document__sensitivity=Document.Sensitivity.CUSTOMER,
        is_published=True,
    ).select_related("document")
    sequence = locked.submissions.count() + 1
    manifest = {
        "tender_id": str(locked.id),
        "tender_version": locked.version,
        "commercial_proposal": {"id": str(commercial_proposal.id), "version": commercial_proposal.version},
        "technical_proposal": {"id": str(technical_proposal.id), "version": technical_proposal.version},
        "documents": [
            {
                "document_id": str(version.document_id),
                "version_id": str(version.id),
                "version": version.version_number,
                "checksum_sha256": version.checksum_sha256,
            }
            for version in published_documents
        ],
    }
    submission = TenderSubmission.objects.create(
        tender=locked,
        sequence=sequence,
        commercial_proposal=commercial_proposal,
        technical_proposal=technical_proposal,
        package_manifest=manifest,
        channel=channel,
        submitted_at=timezone.now(),
        acknowledgement_reference=acknowledgement_reference,
        acknowledgement_received_at=acknowledgement_received_at,
        submitted_by=actor,
        notes=notes,
        created_by=actor,
        updated_by=actor,
    )
    commercial_proposal.status = CommercialProposal.Status.SUBMITTED
    commercial_proposal.updated_by = actor
    commercial_proposal.save(update_fields=["status", "updated_by", "updated_at"])
    technical_proposal.status = TechnicalProposal.Status.SUBMITTED
    technical_proposal.updated_by = actor
    technical_proposal.save(update_fields=["status", "updated_by", "updated_at"])
    transition_tender(
        tender=locked,
        actor=actor,
        target_status=Tender.Status.SUBMITTED,
        reason="Controlled package submitted",
    )
    record_event(actor=actor, action="tender.submitted", entity=submission, changes=manifest)
    return submission


@transaction.atomic
def record_outcome(
    *,
    tender,
    actor,
    decision,
    decision_date,
    customer_reference="",
    award_value=None,
    currency="",
    awarded_scope="",
    loss_reason="",
    comments="",
):
    locked = Tender.objects.select_for_update().get(pk=tender.pk)
    if locked.status != Tender.Status.CLIENT_EVALUATION:
        raise ValidationError({"tender": "Tender must be in client evaluation."})
    if decision_date > timezone.localdate():
        raise ValidationError({"decision_date": "Decision date cannot be in the future."})
    if hasattr(locked, "outcome"):
        raise ValidationError({"tender": "An outcome has already been recorded."})
    if decision == TenderOutcome.Decision.AWARDED and not awarded_scope.strip():
        raise ValidationError({"awarded_scope": "Awarded scope is required for an award."})
    if decision == TenderOutcome.Decision.NOT_AWARDED and not loss_reason.strip():
        raise ValidationError({"loss_reason": "Loss reason is required for a non-award."})
    if decision == TenderOutcome.Decision.NOT_AWARDED and award_value is not None:
        raise ValidationError({"award_value": "Award value is only valid for an awarded tender."})
    if award_value is not None and not currency:
        raise ValidationError({"currency": "Currency is required when award value is provided."})
    outcome = TenderOutcome.objects.create(
        tender=locked,
        decision=decision,
        decision_date=decision_date,
        customer_reference=customer_reference,
        award_value=award_value,
        currency=currency,
        awarded_scope=awarded_scope,
        loss_reason=loss_reason,
        comments=comments,
        recorded_by=actor,
        created_by=actor,
        updated_by=actor,
    )
    target = (
        Tender.Status.AWARDED if decision == TenderOutcome.Decision.AWARDED else Tender.Status.NOT_AWARDED
    )
    transition_tender(tender=locked, actor=actor, target_status=target, reason=loss_reason)
    if target == Tender.Status.NOT_AWARDED:
        transition_tender(
            tender=locked, actor=actor, target_status=Tender.Status.CLOSED, reason="Non-award branch closed"
        )
    record_event(
        actor=actor, action="tender.outcome_recorded", entity=outcome, changes={"decision": decision}
    )
    return outcome


@transaction.atomic
def correct_outcome(*, outcome, actor, reason, **changes):
    if not reason.strip():
        raise ValidationError({"reason": "A correction reason is required."})
    locked = TenderOutcome.objects.select_for_update().get(pk=outcome.pk)
    if "decision" in changes and changes["decision"] != locked.decision:
        raise ValidationError({"decision": "Decision branch changes require a governed reopen process."})
    editable = {
        "decision_date",
        "customer_reference",
        "award_value",
        "currency",
        "awarded_scope",
        "loss_reason",
        "comments",
    }
    changes = {key: value for key, value in changes.items() if key in editable}
    previous = {key: str(getattr(locked, key) or "") for key in changes}
    for key, value in changes.items():
        setattr(locked, key, value)
    locked.updated_by = actor
    locked.save()
    TenderOutcomeHistory.objects.create(
        outcome=locked,
        previous_values=previous,
        new_values={key: str(value or "") for key, value in changes.items()},
        reason=reason,
        actor=actor,
    )
    record_event(
        actor=actor, action="tender.outcome_corrected", entity=locked, changes={"reason": reason, **changes}
    )
    return locked
