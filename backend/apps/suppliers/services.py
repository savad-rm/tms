from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.audit.services import record_event

from .models import Supplier

ALLOWED_STATUS_TRANSITIONS = {
    Supplier.Status.DRAFT: {Supplier.Status.PENDING_APPROVAL},
    Supplier.Status.PENDING_APPROVAL: {Supplier.Status.APPROVED, Supplier.Status.DRAFT},
    Supplier.Status.APPROVED: {Supplier.Status.ACTIVE, Supplier.Status.INACTIVE},
    Supplier.Status.ACTIVE: {Supplier.Status.INACTIVE},
    Supplier.Status.INACTIVE: {Supplier.Status.ACTIVE, Supplier.Status.ARCHIVED},
}


@transaction.atomic
def transition_supplier(*, supplier, actor, target_status, reason=""):
    locked = Supplier.objects.select_for_update().get(pk=supplier.pk)
    if target_status not in ALLOWED_STATUS_TRANSITIONS.get(locked.status, set()):
        raise ValidationError(
            {"target_status": f"Cannot transition supplier from {locked.status} to {target_status}."}
        )
    if target_status == Supplier.Status.APPROVED and not actor.has_perm("suppliers.approve_supplier"):
        raise ValidationError({"target_status": "Supplier approval permission is required."})
    previous = locked.status
    locked.status = target_status
    locked.updated_by = actor
    locked.save(update_fields=["status", "updated_by", "updated_at"])
    record_event(
        actor=actor,
        action="supplier.status_changed",
        entity=locked,
        changes={"from": previous, "to": target_status, "reason": reason},
    )
    return locked
