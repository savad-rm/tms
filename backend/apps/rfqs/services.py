from django.db import transaction
from django.db.models import Max
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.audit.services import record_event
from apps.suppliers.models import Supplier
from apps.tenders.models import Tender, TenderItem
from apps.tenders.services import transition_tender

from .models import (
    Quotation,
    QuotationLine,
    Rfq,
    RfqInvitation,
    RfqItem,
    RfqSequence,
    RfqStatusHistory,
    SupplierSelection,
)


def _next_rfq_number():
    year = timezone.localdate().year
    sequence, _ = RfqSequence.objects.select_for_update().get_or_create(year=year)
    sequence.value += 1
    sequence.save(update_fields=["value"])
    return f"RFQ-{year}-{sequence.value:05d}"


@transaction.atomic
def create_rfq(*, actor, data, item_data, suppliers):
    tender = Tender.objects.select_for_update().get(pk=data["tender"].pk)
    if tender.status != Tender.Status.RFQ_PREPARATION:
        raise ValidationError({"tender": "Tender must be in RFQ preparation."})
    if data["response_deadline"] <= timezone.now():
        raise ValidationError({"response_deadline": "Response deadline must be in the future."})
    if not item_data:
        raise ValidationError({"items": "At least one approved tender item is required."})
    if not suppliers:
        raise ValidationError({"supplier_ids": "At least one active supplier is required."})

    item_ids = [item["tender_item"].pk for item in item_data]
    approved_items = TenderItem.objects.filter(
        pk__in=item_ids, tender=tender, status=TenderItem.Status.APPROVED
    )
    if approved_items.count() != len(set(item_ids)):
        raise ValidationError({"items": "Every item must be approved and belong to this tender."})
    if any(supplier.status != Supplier.Status.ACTIVE for supplier in suppliers):
        raise ValidationError({"supplier_ids": "Only active suppliers may be invited."})

    rfq = Rfq.objects.create(
        **data,
        number=_next_rfq_number(),
        created_by=actor,
        updated_by=actor,
    )
    RfqItem.objects.bulk_create(
        [
            RfqItem(
                rfq=rfq,
                tender_item=item["tender_item"],
                requested_quantity=item["requested_quantity"],
                specification_notes=item.get("specification_notes", ""),
                created_by=actor,
                updated_by=actor,
            )
            for item in item_data
        ]
    )
    RfqInvitation.objects.bulk_create(
        [
            RfqInvitation(rfq=rfq, supplier=supplier, created_by=actor, updated_by=actor)
            for supplier in suppliers
        ]
    )
    RfqStatusHistory.objects.create(
        rfq=rfq, from_status="", to_status=Rfq.Status.DRAFT, actor=actor, reason="RFQ created"
    )
    record_event(actor=actor, action="rfq.created", entity=rfq)
    return rfq


@transaction.atomic
def update_draft_rfq(*, rfq, actor, data, item_data=None, suppliers=None):
    locked = Rfq.objects.select_for_update().get(pk=rfq.pk)
    if locked.status != Rfq.Status.DRAFT:
        raise ValidationError({"status": "Only a draft RFQ can be edited."})
    if "response_deadline" in data and data["response_deadline"] <= timezone.now():
        raise ValidationError({"response_deadline": "Response deadline must be in the future."})
    for field, value in data.items():
        setattr(locked, field, value)
    locked.updated_by = actor
    locked.version += 1
    locked.save()
    if item_data is not None:
        if not item_data:
            raise ValidationError({"items": "At least one approved tender item is required."})
        item_ids = [item["tender_item"].pk for item in item_data]
        approved = TenderItem.objects.filter(
            pk__in=item_ids, tender=locked.tender, status=TenderItem.Status.APPROVED
        )
        if approved.count() != len(set(item_ids)):
            raise ValidationError({"items": "Every item must be approved and belong to this tender."})
        locked.items.all().delete()
        RfqItem.objects.bulk_create(
            [
                RfqItem(
                    rfq=locked,
                    tender_item=item["tender_item"],
                    requested_quantity=item["requested_quantity"],
                    specification_notes=item.get("specification_notes", ""),
                    created_by=actor,
                    updated_by=actor,
                )
                for item in item_data
            ]
        )
    if suppliers is not None:
        if not suppliers or any(supplier.status != Supplier.Status.ACTIVE for supplier in suppliers):
            raise ValidationError({"supplier_ids": "At least one active supplier is required."})
        locked.invitations.all().delete()
        RfqInvitation.objects.bulk_create(
            [
                RfqInvitation(rfq=locked, supplier=supplier, created_by=actor, updated_by=actor)
                for supplier in suppliers
            ]
        )
    record_event(actor=actor, action="rfq.updated", entity=locked)
    return locked


@transaction.atomic
def issue_rfq(*, rfq, actor):
    locked = Rfq.objects.select_for_update().select_related("tender").get(pk=rfq.pk)
    if locked.status not in {Rfq.Status.DRAFT, Rfq.Status.APPROVED}:
        raise ValidationError({"status": "Only a draft or approved RFQ can be issued."})
    if locked.response_deadline <= timezone.now():
        raise ValidationError({"response_deadline": "Response deadline has passed."})
    if not locked.items.exists() or not locked.invitations.exists():
        raise ValidationError({"status": "RFQ requires items and invited suppliers."})
    if locked.items.exclude(tender_item__status=TenderItem.Status.APPROVED).exists():
        raise ValidationError({"items": "All referenced tender items must remain approved."})
    if locked.invitations.exclude(supplier__status=Supplier.Status.ACTIVE).exists():
        raise ValidationError({"suppliers": "All invited suppliers must remain active."})

    previous = locked.status
    now = timezone.now()
    locked.status = Rfq.Status.ISSUED
    locked.issued_at = now
    locked.version += 1
    locked.updated_by = actor
    locked.save(update_fields=["status", "issued_at", "version", "updated_by", "updated_at"])
    locked.invitations.update(status=RfqInvitation.Status.INVITED, invited_at=now)
    RfqStatusHistory.objects.create(
        rfq=locked, from_status=previous, to_status=locked.status, actor=actor, reason="RFQ issued"
    )
    if locked.tender.status == Tender.Status.RFQ_PREPARATION:
        transition_tender(
            tender=locked.tender,
            actor=actor,
            target_status=Tender.Status.RFQ_ISSUED,
            reason=f"Issued {locked.number}",
        )
    record_event(actor=actor, action="rfq.issued", entity=locked)
    return locked


@transaction.atomic
def create_quotation_revision(*, actor, data, line_data):
    rfq = Rfq.objects.select_for_update().get(pk=data["rfq"].pk)
    supplier = data["supplier"]
    if rfq.status not in {Rfq.Status.ISSUED, Rfq.Status.RESPONSE_COLLECTION, Rfq.Status.EVALUATION}:
        raise ValidationError({"rfq": "RFQ is not accepting quotations."})
    if not RfqInvitation.objects.filter(rfq=rfq, supplier=supplier).exists():
        raise ValidationError({"supplier": "Supplier was not invited to this RFQ."})
    if not line_data:
        raise ValidationError({"lines": "At least one quotation line is required."})
    rfq_item_ids = {item.pk for item in rfq.items.all()}
    submitted_item_ids = {item["rfq_item"].pk for item in line_data}
    if len(submitted_item_ids) != len(line_data) or not submitted_item_ids.issubset(rfq_item_ids):
        raise ValidationError({"lines": "Lines must be unique and belong to this RFQ."})
    revision = (
        Quotation.objects.filter(rfq=rfq, supplier=supplier).aggregate(value=Max("revision"))["value"] or 0
    ) + 1
    quotation = Quotation.objects.create(
        **data,
        revision=revision,
        created_by=actor,
        updated_by=actor,
    )
    QuotationLine.objects.bulk_create(
        [
            QuotationLine(
                quotation=quotation,
                created_by=actor,
                updated_by=actor,
                **line,
            )
            for line in line_data
        ]
    )
    record_event(actor=actor, action="quotation.revision_created", entity=quotation)
    return quotation


@transaction.atomic
def update_draft_quotation(*, quotation, actor, data, line_data=None):
    locked = Quotation.objects.select_for_update().get(pk=quotation.pk)
    if locked.status != Quotation.Status.DRAFT:
        raise ValidationError({"status": "Submitted quotation revisions are immutable."})
    data.pop("rfq", None)
    data.pop("supplier", None)
    for field, value in data.items():
        setattr(locked, field, value)
    locked.updated_by = actor
    locked.save()
    if line_data is not None:
        if not line_data:
            raise ValidationError({"lines": "At least one quotation line is required."})
        rfq_item_ids = {item.pk for item in locked.rfq.items.all()}
        submitted_ids = {item["rfq_item"].pk for item in line_data}
        if len(submitted_ids) != len(line_data) or not submitted_ids.issubset(rfq_item_ids):
            raise ValidationError({"lines": "Lines must be unique and belong to this RFQ."})
        locked.lines.all().delete()
        QuotationLine.objects.bulk_create(
            [
                QuotationLine(
                    quotation=locked,
                    created_by=actor,
                    updated_by=actor,
                    **line,
                )
                for line in line_data
            ]
        )
    record_event(actor=actor, action="quotation.updated", entity=locked)
    return locked


@transaction.atomic
def submit_quotation(*, quotation, actor):
    locked = Quotation.objects.select_for_update().select_related("rfq", "supplier").get(pk=quotation.pk)
    if locked.status != Quotation.Status.DRAFT:
        raise ValidationError({"status": "Only a draft quotation can be submitted."})
    if not locked.lines.exists():
        raise ValidationError({"lines": "Quotation requires at least one line."})
    now = timezone.now()
    Quotation.objects.filter(
        rfq=locked.rfq, supplier=locked.supplier, status=Quotation.Status.SUBMITTED
    ).exclude(pk=locked.pk).update(status=Quotation.Status.SUPERSEDED, updated_at=now)
    locked.status = Quotation.Status.SUBMITTED
    locked.submitted_at = now
    locked.updated_by = actor
    locked.save(update_fields=["status", "submitted_at", "updated_by", "updated_at"])
    RfqInvitation.objects.filter(rfq=locked.rfq, supplier=locked.supplier).update(
        status=RfqInvitation.Status.RESPONDED, responded_at=now
    )
    if locked.rfq.status == Rfq.Status.ISSUED:
        locked.rfq.status = Rfq.Status.RESPONSE_COLLECTION
        locked.rfq.save(update_fields=["status", "updated_at"])
    record_event(actor=actor, action="quotation.submitted", entity=locked)
    return locked


@transaction.atomic
def select_supplier(*, rfq, quotation, actor, rationale):
    locked = Rfq.objects.select_for_update().get(pk=rfq.pk)
    selected_quote = Quotation.objects.select_for_update().select_related("supplier").get(pk=quotation.pk)
    if selected_quote.rfq_id != locked.pk or selected_quote.status != Quotation.Status.SUBMITTED:
        raise ValidationError({"quotation": "Select a submitted quotation from this RFQ."})
    if hasattr(locked, "selection"):
        raise ValidationError({"quotation": "A supplier has already been selected."})
    if not rationale.strip():
        raise ValidationError({"rationale": "Selection rationale is required."})
    selection = SupplierSelection.objects.create(
        rfq=locked,
        quotation=selected_quote,
        rationale=rationale,
        created_by=actor,
        updated_by=actor,
    )
    selected_quote.status = Quotation.Status.SELECTED
    selected_quote.updated_by = actor
    selected_quote.save(update_fields=["status", "updated_by", "updated_at"])
    previous = locked.status
    locked.status = Rfq.Status.SUPPLIER_SELECTED
    locked.version += 1
    locked.updated_by = actor
    locked.save(update_fields=["status", "version", "updated_by", "updated_at"])
    RfqStatusHistory.objects.create(
        rfq=locked,
        from_status=previous,
        to_status=locked.status,
        actor=actor,
        reason=rationale,
    )
    record_event(
        actor=actor,
        action="rfq.supplier_selected",
        entity=locked,
        changes={"quotationId": str(selected_quote.pk), "supplierId": str(selected_quote.supplier_id)},
    )
    return selection
