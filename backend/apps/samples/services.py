from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.audit.services import record_event

from .models import SampleRequest, SampleStatusHistory

ALLOWED_TRANSITIONS = {
    SampleRequest.Status.REQUESTED: {SampleRequest.Status.APPROVED, SampleRequest.Status.CANCELLED},
    SampleRequest.Status.APPROVED: {SampleRequest.Status.PREPARED, SampleRequest.Status.CANCELLED},
    SampleRequest.Status.PREPARED: {SampleRequest.Status.DISPATCHED, SampleRequest.Status.CANCELLED},
    SampleRequest.Status.DISPATCHED: {SampleRequest.Status.DELIVERED},
    SampleRequest.Status.DELIVERED: {SampleRequest.Status.EVALUATED},
    SampleRequest.Status.EVALUATED: {SampleRequest.Status.RETURNED, SampleRequest.Status.COMPLETED},
    SampleRequest.Status.RETURNED: {SampleRequest.Status.COMPLETED},
}


@transaction.atomic
def create_sample(*, actor, validated_data):
    item = validated_data["tender_item"]
    if item.tender_id != validated_data["tender"].id:
        raise ValidationError({"tender_item": "Tender item must belong to the selected tender."})
    if validated_data.get("return_required") and not validated_data.get("expected_return_date"):
        raise ValidationError({"expected_return_date": "Required when the sample must be returned."})
    sample = SampleRequest.objects.create(
        **validated_data,
        unit_of_measure_snapshot=item.unit_of_measure,
        created_by=actor,
        updated_by=actor,
    )
    SampleStatusHistory.objects.create(
        sample=sample, from_status="", to_status=sample.status, actor=actor, reason="Sample requested"
    )
    record_event(actor=actor, action="sample.created", entity=sample)
    return sample


@transaction.atomic
def transition_sample(*, sample, actor, target_status, reason="", evaluation_result="", evaluation_notes=""):
    locked = SampleRequest.objects.select_for_update().get(pk=sample.pk)
    if target_status not in ALLOWED_TRANSITIONS.get(locked.status, set()):
        raise ValidationError(
            {"target_status": f"Cannot transition from {locked.status} to {target_status}."}
        )
    if target_status == SampleRequest.Status.EVALUATED and not evaluation_result:
        raise ValidationError({"evaluation_result": "An evaluation result is required."})
    if target_status == SampleRequest.Status.RETURNED and not locked.return_required:
        raise ValidationError({"target_status": "This sample is not marked for return."})
    if (
        target_status == SampleRequest.Status.COMPLETED
        and locked.return_required
        and locked.status != SampleRequest.Status.RETURNED
    ):
        raise ValidationError(
            {"target_status": "Returned samples must be recorded as returned before completion."}
        )
    previous = locked.status
    locked.status = target_status
    locked.updated_by = actor
    if target_status == SampleRequest.Status.DISPATCHED:
        locked.dispatched_at = timezone.now()
    elif target_status == SampleRequest.Status.DELIVERED:
        locked.delivered_at = timezone.now()
    elif target_status == SampleRequest.Status.RETURNED:
        locked.returned_at = timezone.now()
    elif target_status == SampleRequest.Status.EVALUATED:
        locked.evaluation_result = evaluation_result
        locked.evaluation_notes = evaluation_notes
    locked.save()
    SampleStatusHistory.objects.create(
        sample=locked, from_status=previous, to_status=target_status, actor=actor, reason=reason
    )
    record_event(
        actor=actor,
        action="sample.transitioned",
        entity=locked,
        changes={"from": previous, "to": target_status},
    )
    return locked
