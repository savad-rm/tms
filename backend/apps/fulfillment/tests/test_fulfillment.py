from datetime import timedelta
from decimal import Decimal

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.customers.models import Customer
from apps.documents.models import Document
from apps.documents.services import add_document_version
from apps.fulfillment.models import InvoiceEvidence, Shipment, SupplierOrder
from apps.fulfillment.services import (
    activate_customer_order,
    close_awarded_tender,
    complete_customer_order,
    create_customer_order,
    create_invoice_evidence,
    create_shipment,
    create_supplier_order,
    transition_invoice,
    transition_shipment,
    transition_supplier_order,
)
from apps.identity.models import User
from apps.suppliers.models import Supplier
from apps.tenders.models import Tender, TenderItem


@pytest.fixture
def fulfillment_context(db, tmp_path):
    user = User.objects.create_superuser(
        email="fulfillment@example.com", password="test", display_name="Fulfillment Owner"
    )
    customer = Customer.objects.create(code="FUL", legal_name="Fulfillment Customer", status="active")
    supplier = Supplier.objects.create(code="FUL-SUP", legal_name="Active Supplier", status="active")
    tender = Tender.objects.create(
        number="TND-FUL-1",
        title="Awarded tender",
        customer=customer,
        source="portal",
        department="Sales",
        category="Medical",
        submission_deadline=timezone.now() + timedelta(days=10),
        owner=user,
        status=Tender.Status.AWARDED,
    )
    item = TenderItem.objects.create(
        tender=tender,
        line_number=1,
        description="Awarded item",
        quantity=Decimal("10"),
        unit_of_measure="each",
        status=TenderItem.Status.APPROVED,
    )
    document = Document.objects.create(
        tender=tender,
        module="fulfillment",
        category="evidence",
        display_name="Fulfillment evidence",
        created_by=user,
        updated_by=user,
    )
    with override_settings(MEDIA_ROOT=tmp_path, TMS_REQUIRE_MALWARE_SCAN=False):
        evidence = add_document_version(
            document=document,
            upload=SimpleUploadedFile("evidence.txt", b"verified evidence", "text/plain"),
            actor=user,
        )
    return user, supplier, tender, item, evidence


def _complete_shipment(shipment, user, evidence):
    for target in [
        Shipment.Status.PLANNED,
        Shipment.Status.READY,
        Shipment.Status.DISPATCHED,
        Shipment.Status.IN_TRANSIT,
    ]:
        shipment = transition_shipment(shipment=shipment, actor=user, target_status=target)
    shipment = transition_shipment(
        shipment=shipment,
        actor=user,
        target_status=Shipment.Status.DELIVERED,
        proof_of_delivery=evidence,
    )
    shipment = transition_shipment(
        shipment=shipment,
        actor=user,
        target_status=Shipment.Status.INSPECTED,
        inspection_result=Shipment.InspectionResult.ACCEPTED,
    )
    shipment = transition_shipment(shipment=shipment, actor=user, target_status=Shipment.Status.ACCEPTED)
    return transition_shipment(shipment=shipment, actor=user, target_status=Shipment.Status.COMPLETED)


@pytest.mark.django_db
def test_partial_fulfillment_invoice_payment_and_closure(fulfillment_context):
    user, supplier, tender, item, evidence = fulfillment_context
    customer_order = create_customer_order(
        actor=user,
        data={
            "tender": tender,
            "customer_po_number": "CPO-100",
            "order_date": timezone.localdate(),
            "currency": "USD",
            "evidence_document_version": evidence,
        },
        line_data=[{"tender_item": item, "quantity": Decimal("10"), "unit_price": Decimal("10")}],
    )
    customer_order = activate_customer_order(order=customer_order, actor=user)
    customer_line = customer_order.lines.get()
    supplier_order = create_supplier_order(
        actor=user,
        data={"customer_order": customer_order, "supplier": supplier, "currency": "USD"},
        line_data=[
            {"customer_order_line": customer_line, "quantity": Decimal("10"), "unit_price": Decimal("6")}
        ],
    )
    supplier_order = transition_supplier_order(
        order=supplier_order, actor=user, target_status=SupplierOrder.Status.APPROVED
    )
    supplier_order = transition_supplier_order(
        order=supplier_order, actor=user, target_status=SupplierOrder.Status.ISSUED
    )
    supplier_order = transition_supplier_order(
        order=supplier_order,
        actor=user,
        target_status=SupplierOrder.Status.ACKNOWLEDGED,
        acknowledgement_reference="SUP-ACK-1",
    )
    supplier_line = supplier_order.lines.get()
    first = create_shipment(
        actor=user,
        data={"supplier_order": supplier_order, "carrier": "Carrier A"},
        line_data=[{"supplier_order_line": supplier_line, "quantity": Decimal("4")}],
    )
    _complete_shipment(first, user, evidence)
    supplier_order.refresh_from_db()
    assert supplier_order.status == SupplierOrder.Status.PARTIALLY_DELIVERED
    second = create_shipment(
        actor=user,
        data={"supplier_order": supplier_order, "carrier": "Carrier B"},
        line_data=[{"supplier_order_line": supplier_line, "quantity": Decimal("6")}],
    )
    _complete_shipment(second, user, evidence)
    supplier_order.refresh_from_db()
    assert supplier_order.status == SupplierOrder.Status.FULLY_DELIVERED
    supplier_order = transition_supplier_order(
        order=supplier_order, actor=user, target_status=SupplierOrder.Status.COMPLETED
    )
    customer_order = complete_customer_order(order=customer_order, actor=user)
    invoice = create_invoice_evidence(
        actor=user,
        validated_data={
            "customer_order": customer_order,
            "external_invoice_number": "INV-100",
            "amount": Decimal("100"),
            "currency": "USD",
            "submitted_at": timezone.now(),
            "invoice_document": evidence,
        },
    )
    invoice = transition_invoice(
        invoice=invoice,
        actor=user,
        target_status=InvoiceEvidence.Status.ACKNOWLEDGED,
        acknowledgement_reference="INV-ACK-1",
    )
    transition_invoice(
        invoice=invoice,
        actor=user,
        target_status=InvoiceEvidence.Status.PAID,
        payment_reference="PAY-100",
        payment_document=evidence,
    )
    closure = close_awarded_tender(tender=tender, actor=user, reason="All obligations verified")
    tender.refresh_from_db()
    assert tender.status == Tender.Status.CLOSED
    assert closure.verification_snapshot["shipments"] == 2


@pytest.mark.django_db
def test_supplier_and_shipment_quantities_cannot_exceed_commitment(fulfillment_context):
    user, supplier, tender, item, _ = fulfillment_context
    order = create_customer_order(
        actor=user,
        data={
            "tender": tender,
            "customer_po_number": "CPO-200",
            "order_date": timezone.localdate(),
            "currency": "USD",
        },
        line_data=[{"tender_item": item, "quantity": Decimal("5"), "unit_price": Decimal("10")}],
    )
    order = activate_customer_order(order=order, actor=user)
    line = order.lines.get()
    with pytest.raises(ValidationError):
        create_supplier_order(
            actor=user,
            data={"customer_order": order, "supplier": supplier, "currency": "USD"},
            line_data=[{"customer_order_line": line, "quantity": Decimal("6"), "unit_price": Decimal("5")}],
        )
