from decimal import Decimal

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.audit.services import record_event
from apps.documents.models import DocumentVersion
from apps.suppliers.models import Supplier
from apps.tenders.models import NumberSequence, Tender, TenderItem
from apps.tenders.services import transition_tender

from .models import (
    CustomerOrder,
    CustomerOrderLine,
    FulfillmentStatusHistory,
    InvoiceEvidence,
    Shipment,
    ShipmentLine,
    SupplierOrder,
    SupplierOrderLine,
    TenderClosure,
)


def _next_number(prefix, key):
    year = timezone.localdate().year
    sequence, _ = NumberSequence.objects.select_for_update().get_or_create(key=f"{key}-{year}")
    sequence.value += 1
    sequence.save(update_fields=["value"])
    return f"{prefix}-{year}-{sequence.value:05d}"


def _history(entity, actor, previous, target, reason=""):
    FulfillmentStatusHistory.objects.create(
        entity_type=entity._meta.model_name,
        entity_id=entity.id,
        from_status=previous,
        to_status=target,
        actor=actor,
        reason=reason,
    )


def _validate_document(version, tender, field):
    if version.document.tender_id != tender.id:
        raise ValidationError({field: "Evidence document must belong to the same tender."})
    if version.scan_status not in {
        DocumentVersion.ScanStatus.CLEAN,
        DocumentVersion.ScanStatus.NOT_REQUIRED,
    }:
        raise ValidationError({field: "Evidence document must pass its safety review."})


@transaction.atomic
def create_customer_order(*, actor, data, line_data):
    data = dict(data)
    tender = Tender.objects.select_for_update().get(pk=data.pop("tender").pk)
    if tender.status != Tender.Status.AWARDED:
        raise ValidationError({"tender": "Customer orders can only be registered for awarded tenders."})
    if not line_data:
        raise ValidationError({"lines": "At least one customer order line is required."})
    evidence = data.get("evidence_document_version")
    if evidence:
        _validate_document(evidence, tender, "evidence_document_version")
    order = CustomerOrder.objects.create(
        **data,
        tender=tender,
        number=_next_number("CO", "customer-order"),
        created_by=actor,
        updated_by=actor,
    )
    seen = set()
    for index, line in enumerate(line_data, 1):
        item = TenderItem.objects.select_for_update().get(pk=line["tender_item"].pk)
        if item.tender_id != tender.id:
            raise ValidationError({"lines": "Every order line must belong to the awarded tender."})
        if item.id in seen:
            raise ValidationError({"lines": "A tender item may appear only once in an order."})
        already_ordered = CustomerOrderLine.objects.filter(tender_item=item).exclude(
            order__status=CustomerOrder.Status.CANCELLED
        ).aggregate(total=Sum("quantity"))["total"] or Decimal("0")
        if already_ordered + line["quantity"] > item.quantity:
            raise ValidationError(
                {"lines": f"Customer order quantity exceeds awarded tender line {item.line_number}."}
            )
        seen.add(item.id)
        CustomerOrderLine.objects.create(
            order=order,
            tender_item=item,
            line_number=index,
            description_snapshot=item.description,
            unit_of_measure_snapshot=item.unit_of_measure,
            quantity=line["quantity"],
            unit_price=line["unit_price"],
            created_by=actor,
            updated_by=actor,
        )
    _history(order, actor, "", order.status, "Customer PO registered")
    record_event(actor=actor, action="customer_order.created", entity=order)
    return order


@transaction.atomic
def activate_customer_order(*, order, actor):
    locked = CustomerOrder.objects.select_for_update().get(pk=order.pk)
    if locked.status != CustomerOrder.Status.REGISTERED:
        raise ValidationError({"status": "Only registered customer orders can be activated."})
    previous = locked.status
    locked.status = CustomerOrder.Status.ACTIVE
    locked.updated_by = actor
    locked.save(update_fields=["status", "updated_by", "updated_at"])
    _history(locked, actor, previous, locked.status, "Customer commitment validated")
    record_event(actor=actor, action="customer_order.activated", entity=locked)
    return locked


@transaction.atomic
def create_supplier_order(*, actor, data, line_data):
    data = dict(data)
    customer_order = CustomerOrder.objects.select_for_update().get(pk=data.pop("customer_order").pk)
    if customer_order.status != CustomerOrder.Status.ACTIVE:
        raise ValidationError({"customer_order": "Customer order must be active."})
    if data["supplier"].status != Supplier.Status.ACTIVE:
        raise ValidationError({"supplier": "Supplier must be active."})
    if not line_data:
        raise ValidationError({"lines": "At least one supplier order line is required."})
    order = SupplierOrder.objects.create(
        **data,
        customer_order=customer_order,
        number=_next_number("SPO", "supplier-order"),
        created_by=actor,
        updated_by=actor,
    )
    for index, line in enumerate(line_data, 1):
        customer_line = CustomerOrderLine.objects.select_for_update().get(pk=line["customer_order_line"].pk)
        if customer_line.order_id != customer_order.id:
            raise ValidationError({"lines": "Supplier lines must reference the selected customer order."})
        committed = customer_line.supplier_order_lines.exclude(
            order__status=SupplierOrder.Status.CANCELLED
        ).aggregate(total=Sum("quantity"))["total"] or Decimal("0")
        if committed + line["quantity"] > customer_line.quantity:
            raise ValidationError(
                {"lines": f"Ordered quantity exceeds customer line {customer_line.line_number}."}
            )
        SupplierOrderLine.objects.create(
            order=order,
            customer_order_line=customer_line,
            line_number=index,
            quantity=line["quantity"],
            unit_price=line["unit_price"],
            created_by=actor,
            updated_by=actor,
        )
    _history(order, actor, "", order.status, "Supplier PO drafted")
    record_event(actor=actor, action="supplier_order.created", entity=order)
    return order


@transaction.atomic
def transition_supplier_order(*, order, actor, target_status, reason="", acknowledgement_reference=""):
    locked = SupplierOrder.objects.select_for_update().get(pk=order.pk)
    allowed = {
        SupplierOrder.Status.DRAFT: {SupplierOrder.Status.APPROVED, SupplierOrder.Status.CANCELLED},
        SupplierOrder.Status.APPROVED: {SupplierOrder.Status.ISSUED, SupplierOrder.Status.CANCELLED},
        SupplierOrder.Status.ISSUED: {SupplierOrder.Status.ACKNOWLEDGED},
        SupplierOrder.Status.FULLY_DELIVERED: {SupplierOrder.Status.COMPLETED},
    }
    if target_status not in allowed.get(locked.status, set()):
        raise ValidationError(
            {"target_status": f"Cannot transition from {locked.status} to {target_status}."}
        )
    if target_status == SupplierOrder.Status.ACKNOWLEDGED and not acknowledgement_reference.strip():
        raise ValidationError(
            {"acknowledgement_reference": "Supplier acknowledgement reference is required."}
        )
    previous = locked.status
    locked.status = target_status
    locked.updated_by = actor
    now = timezone.now()
    if target_status == SupplierOrder.Status.APPROVED:
        locked.approved_at = now
    elif target_status == SupplierOrder.Status.ISSUED:
        locked.issued_at = now
    elif target_status == SupplierOrder.Status.ACKNOWLEDGED:
        locked.acknowledged_at = now
        locked.supplier_acknowledgement_reference = acknowledgement_reference
    locked.save()
    _history(locked, actor, previous, target_status, reason)
    record_event(
        actor=actor, action="supplier_order.transitioned", entity=locked, changes={"to": target_status}
    )
    return locked


@transaction.atomic
def create_shipment(*, actor, data, line_data):
    data = dict(data)
    order = SupplierOrder.objects.select_for_update().get(pk=data.pop("supplier_order").pk)
    if order.status not in {
        SupplierOrder.Status.ACKNOWLEDGED,
        SupplierOrder.Status.PARTIALLY_DELIVERED,
    }:
        raise ValidationError(
            {"supplier_order": "Supplier PO must be acknowledged before shipment planning."}
        )
    if not line_data:
        raise ValidationError({"lines": "At least one shipment line is required."})
    shipment = Shipment.objects.create(
        **data,
        supplier_order=order,
        number=_next_number("SHP", "shipment"),
        created_by=actor,
        updated_by=actor,
    )
    for line in line_data:
        order_line = SupplierOrderLine.objects.select_for_update().get(pk=line["supplier_order_line"].pk)
        if order_line.order_id != order.id:
            raise ValidationError({"lines": "Shipment lines must belong to the selected supplier PO."})
        planned = order_line.shipment_lines.exclude(shipment__status=Shipment.Status.CANCELLED).aggregate(
            total=Sum("quantity")
        )["total"] or Decimal("0")
        if planned + line["quantity"] > order_line.quantity:
            raise ValidationError(
                {"lines": f"Shipment quantity exceeds supplier PO line {order_line.line_number}."}
            )
        ShipmentLine.objects.create(
            shipment=shipment,
            supplier_order_line=order_line,
            quantity=line["quantity"],
            created_by=actor,
            updated_by=actor,
        )
    _history(shipment, actor, "", shipment.status, "Shipment created")
    record_event(actor=actor, action="shipment.created", entity=shipment)
    return shipment


@transaction.atomic
def transition_shipment(
    *,
    shipment,
    actor,
    target_status,
    reason="",
    proof_of_delivery=None,
    inspection_result="",
    inspection_notes="",
    exception_notes="",
):
    locked = (
        Shipment.objects.select_for_update()
        .select_related("supplier_order__customer_order__tender")
        .get(pk=shipment.pk)
    )
    allowed = {
        Shipment.Status.DRAFT: {Shipment.Status.PLANNED, Shipment.Status.CANCELLED},
        Shipment.Status.PLANNED: {Shipment.Status.READY, Shipment.Status.CANCELLED},
        Shipment.Status.READY: {Shipment.Status.DISPATCHED, Shipment.Status.CANCELLED},
        Shipment.Status.DISPATCHED: {Shipment.Status.IN_TRANSIT},
        Shipment.Status.IN_TRANSIT: {Shipment.Status.DELIVERED},
        Shipment.Status.DELIVERED: {Shipment.Status.INSPECTED},
        Shipment.Status.INSPECTED: {Shipment.Status.ACCEPTED},
        Shipment.Status.ACCEPTED: {Shipment.Status.COMPLETED},
    }
    if target_status not in allowed.get(locked.status, set()):
        raise ValidationError(
            {"target_status": f"Cannot transition from {locked.status} to {target_status}."}
        )
    if target_status == Shipment.Status.DELIVERED:
        if not proof_of_delivery:
            raise ValidationError({"proof_of_delivery": "Proof of delivery is required."})
        _validate_document(
            proof_of_delivery, locked.supplier_order.customer_order.tender, "proof_of_delivery"
        )
    if target_status == Shipment.Status.INSPECTED and not inspection_result:
        raise ValidationError({"inspection_result": "Inspection result is required."})
    if (
        target_status == Shipment.Status.INSPECTED
        and inspection_result == Shipment.InspectionResult.REJECTED
        and not exception_notes.strip()
    ):
        raise ValidationError({"exception_notes": "Rejected inspection requires exception details."})
    if (
        target_status == Shipment.Status.ACCEPTED
        and locked.inspection_result == Shipment.InspectionResult.REJECTED
    ):
        raise ValidationError({"target_status": "Rejected goods cannot be accepted."})
    previous = locked.status
    locked.status = target_status
    locked.updated_by = actor
    now = timezone.now()
    if target_status == Shipment.Status.DISPATCHED:
        locked.dispatched_at = now
    elif target_status == Shipment.Status.DELIVERED:
        locked.delivered_at = now
        locked.proof_of_delivery = proof_of_delivery
    elif target_status == Shipment.Status.INSPECTED:
        locked.inspected_at = now
        locked.inspection_result = inspection_result
        locked.inspection_notes = inspection_notes
        locked.exception_notes = exception_notes
    locked.save()
    _history(locked, actor, previous, target_status, reason)
    record_event(actor=actor, action="shipment.transitioned", entity=locked, changes={"to": target_status})
    if target_status == Shipment.Status.COMPLETED:
        _refresh_supplier_delivery_status(locked.supplier_order, actor)
    return locked


def _refresh_supplier_delivery_status(order, actor):
    locked = SupplierOrder.objects.select_for_update().get(pk=order.pk)
    quantities = locked.lines.aggregate(ordered=Sum("quantity"))["ordered"] or Decimal("0")
    delivered = ShipmentLine.objects.filter(
        supplier_order_line__order=locked,
        shipment__status=Shipment.Status.COMPLETED,
    ).aggregate(total=Sum("quantity"))["total"] or Decimal("0")
    target = (
        SupplierOrder.Status.FULLY_DELIVERED
        if delivered >= quantities
        else SupplierOrder.Status.PARTIALLY_DELIVERED
    )
    previous = locked.status
    locked.status = target
    locked.updated_by = actor
    locked.save(update_fields=["status", "updated_by", "updated_at"])
    _history(locked, actor, previous, target, "Derived from completed shipments")


@transaction.atomic
def complete_customer_order(*, order, actor):
    locked = CustomerOrder.objects.select_for_update().get(pk=order.pk)
    if locked.status != CustomerOrder.Status.ACTIVE:
        raise ValidationError({"status": "Only active customer orders can be completed."})
    for line in locked.lines.all():
        accepted = ShipmentLine.objects.filter(
            supplier_order_line__customer_order_line=line,
            shipment__status=Shipment.Status.COMPLETED,
        ).aggregate(total=Sum("quantity"))["total"] or Decimal("0")
        if accepted < line.quantity:
            raise ValidationError(
                {"status": f"Customer order line {line.line_number} is not fully delivered."}
            )
    previous = locked.status
    locked.status = CustomerOrder.Status.COMPLETED
    locked.updated_by = actor
    locked.save(update_fields=["status", "updated_by", "updated_at"])
    _history(locked, actor, previous, locked.status, "All lines accepted")
    record_event(actor=actor, action="customer_order.completed", entity=locked)
    return locked


@transaction.atomic
def create_invoice_evidence(*, actor, validated_data):
    validated_data = dict(validated_data)
    order = CustomerOrder.objects.select_for_update().get(pk=validated_data.pop("customer_order").pk)
    if order.status not in {CustomerOrder.Status.ACTIVE, CustomerOrder.Status.COMPLETED}:
        raise ValidationError({"customer_order": "Invoice evidence requires an active customer order."})
    if validated_data["currency"] != order.currency:
        raise ValidationError({"currency": "Invoice currency must match the customer order."})
    invoiced = order.invoice_evidence.exclude(status=InvoiceEvidence.Status.VOIDED).aggregate(
        total=Sum("amount")
    )["total"] or Decimal("0")
    if invoiced + validated_data["amount"] > order.total_amount:
        raise ValidationError({"amount": "Invoice amount exceeds the remaining customer order value."})
    _validate_document(validated_data["invoice_document"], order.tender, "invoice_document")
    invoice = InvoiceEvidence.objects.create(
        **validated_data, customer_order=order, created_by=actor, updated_by=actor
    )
    record_event(actor=actor, action="invoice_evidence.created", entity=invoice)
    return invoice


@transaction.atomic
def transition_invoice(
    *,
    invoice,
    actor,
    target_status,
    acknowledgement_reference="",
    payment_reference="",
    payment_document=None,
):
    locked = (
        InvoiceEvidence.objects.select_for_update()
        .select_related("customer_order__tender")
        .get(pk=invoice.pk)
    )
    allowed = {
        InvoiceEvidence.Status.SUBMITTED: {
            InvoiceEvidence.Status.ACKNOWLEDGED,
            InvoiceEvidence.Status.VOIDED,
        },
        InvoiceEvidence.Status.ACKNOWLEDGED: {InvoiceEvidence.Status.PAID, InvoiceEvidence.Status.VOIDED},
    }
    if target_status not in allowed.get(locked.status, set()):
        raise ValidationError(
            {"target_status": f"Cannot transition from {locked.status} to {target_status}."}
        )
    if target_status == InvoiceEvidence.Status.ACKNOWLEDGED and not acknowledgement_reference.strip():
        raise ValidationError({"acknowledgement_reference": "Acknowledgement reference is required."})
    if target_status == InvoiceEvidence.Status.PAID:
        if not payment_reference.strip() or not payment_document:
            raise ValidationError(
                {"payment_reference": "Payment reference and evidence document are required."}
            )
        _validate_document(payment_document, locked.customer_order.tender, "payment_document")
        locked.paid_at = timezone.now()
        locked.payment_reference = payment_reference
        locked.payment_document = payment_document
    if target_status == InvoiceEvidence.Status.ACKNOWLEDGED:
        locked.acknowledgement_reference = acknowledgement_reference
    locked.status = target_status
    locked.updated_by = actor
    locked.save()
    record_event(
        actor=actor, action="invoice_evidence.transitioned", entity=locked, changes={"to": target_status}
    )
    return locked


@transaction.atomic
def close_awarded_tender(*, tender, actor, reason):
    locked = Tender.objects.select_for_update().get(pk=tender.pk)
    if locked.status != Tender.Status.AWARDED:
        raise ValidationError({"tender": "Only awarded tenders can use fulfillment closure."})
    if not reason.strip():
        raise ValidationError({"reason": "A closure reason is required."})
    orders = locked.customer_orders.all()
    blockers = []
    if not orders.exists():
        blockers.append("No customer order is registered")
    if orders.exclude(status=CustomerOrder.Status.COMPLETED).exists():
        blockers.append("Customer orders remain incomplete")
    if (
        SupplierOrder.objects.filter(customer_order__tender=locked)
        .exclude(status=SupplierOrder.Status.COMPLETED)
        .exists()
    ):
        blockers.append("Supplier orders remain incomplete")
    if (
        Shipment.objects.filter(supplier_order__customer_order__tender=locked)
        .exclude(status=Shipment.Status.COMPLETED)
        .exists()
    ):
        blockers.append("Shipments remain incomplete")
    for order in orders:
        paid_invoices = order.invoice_evidence.filter(status=InvoiceEvidence.Status.PAID)
        paid = paid_invoices.aggregate(total=Sum("amount"))["total"] or Decimal("0")
        if not paid_invoices.exists() or paid < order.total_amount:
            blockers.append(f"Payment evidence is incomplete for {order.number}")
    if blockers:
        raise ValidationError({"tender": blockers})
    snapshot = {
        "customer_orders": orders.count(),
        "supplier_orders": SupplierOrder.objects.filter(customer_order__tender=locked).count(),
        "shipments": Shipment.objects.filter(supplier_order__customer_order__tender=locked).count(),
        "paid_invoices": InvoiceEvidence.objects.filter(
            customer_order__tender=locked, status=InvoiceEvidence.Status.PAID
        ).count(),
    }
    closure = TenderClosure.objects.create(
        tender=locked,
        closed_at=timezone.now(),
        reason=reason,
        closed_by=actor,
        verification_snapshot=snapshot,
        created_by=actor,
        updated_by=actor,
    )
    transition_tender(tender=locked, actor=actor, target_status=Tender.Status.CLOSED, reason=reason)
    record_event(actor=actor, action="tender.fulfillment_closed", entity=closure, changes=snapshot)
    return closure
