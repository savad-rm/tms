from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from rest_framework.test import APIClient

from apps.customers.models import Customer
from apps.identity.models import User
from apps.products.models import Product, ProductCategory
from apps.rfqs.models import Quotation, Rfq, SupplierSelection
from apps.rfqs.services import (
    create_quotation_revision,
    create_rfq,
    issue_rfq,
    select_supplier,
    submit_quotation,
)
from apps.suppliers.models import Supplier
from apps.tenders.models import Tender, TenderItem


@pytest.fixture
def sourcing_context(db):
    user = User.objects.create_superuser(
        email="procurement@example.com",
        password="test-password",
        display_name="Procurement Manager",
    )
    customer = Customer.objects.create(code="CUS-101", legal_name="National Hospital", status="active")
    category = ProductCategory.objects.create(code="MON", name="Patient monitors")
    product = Product.objects.create(
        sku="MON-001",
        name="Bedside patient monitor",
        category=category,
        unit_of_measure="each",
        status=Product.Status.ACTIVE,
    )
    tender = Tender.objects.create(
        number="TND-2026-10101",
        title="Patient monitoring equipment",
        customer=customer,
        source="portal",
        department="Sales",
        category="Medical equipment",
        submission_deadline=timezone.now() + timedelta(days=30),
        owner=user,
        status=Tender.Status.RFQ_PREPARATION,
    )
    tender_item = TenderItem.objects.create(
        tender=tender,
        line_number=1,
        product=product,
        description="Multiparameter bedside patient monitor",
        quantity=Decimal("10"),
        unit_of_measure="each",
        status=TenderItem.Status.APPROVED,
    )
    supplier = Supplier.objects.create(
        code="SUP-101", legal_name="Clinical Devices Ltd", status=Supplier.Status.ACTIVE
    )
    return user, tender, tender_item, supplier


@pytest.mark.django_db
def test_issue_rfq_advances_tender_and_marks_invitations(sourcing_context):
    user, tender, tender_item, supplier = sourcing_context
    rfq = create_rfq(
        actor=user,
        data={
            "tender": tender,
            "title": "Patient monitor sourcing",
            "response_deadline": timezone.now() + timedelta(days=7),
        },
        item_data=[{"tender_item": tender_item, "requested_quantity": Decimal("10")}],
        suppliers=[supplier],
    )
    issued = issue_rfq(rfq=rfq, actor=user)
    tender.refresh_from_db()
    assert issued.status == Rfq.Status.ISSUED
    assert issued.invitations.get().status == "invited"
    assert tender.status == Tender.Status.RFQ_ISSUED


@pytest.mark.django_db
def test_quotation_revisions_preserve_history_and_selection(sourcing_context):
    user, tender, tender_item, supplier = sourcing_context
    rfq = create_rfq(
        actor=user,
        data={
            "tender": tender,
            "title": "Patient monitor sourcing",
            "response_deadline": timezone.now() + timedelta(days=7),
        },
        item_data=[{"tender_item": tender_item, "requested_quantity": Decimal("10")}],
        suppliers=[supplier],
    )
    rfq = issue_rfq(rfq=rfq, actor=user)
    rfq_item = rfq.items.get()

    first = create_quotation_revision(
        actor=user,
        data={
            "rfq": rfq,
            "supplier": supplier,
            "currency": "USD",
            "quotation_date": timezone.localdate(),
        },
        line_data=[
            {
                "rfq_item": rfq_item,
                "unit_price": Decimal("1200"),
                "offered_quantity": Decimal("10"),
            }
        ],
    )
    submit_quotation(quotation=first, actor=user)

    second = create_quotation_revision(
        actor=user,
        data={
            "rfq": rfq,
            "supplier": supplier,
            "currency": "USD",
            "quotation_date": timezone.localdate(),
        },
        line_data=[
            {
                "rfq_item": rfq_item,
                "unit_price": Decimal("1150"),
                "offered_quantity": Decimal("10"),
            }
        ],
    )
    submit_quotation(quotation=second, actor=user)
    first.refresh_from_db()
    assert first.status == Quotation.Status.SUPERSEDED
    assert second.revision == 2

    selection = select_supplier(
        rfq=rfq,
        quotation=second,
        actor=user,
        rationale="Lowest compliant offer with acceptable lead time.",
    )
    assert SupplierSelection.objects.get(pk=selection.pk).quotation_id == second.id
    second.refresh_from_db()
    assert second.status == Quotation.Status.SELECTED


@pytest.mark.django_db
def test_uninvited_supplier_cannot_submit_revision(sourcing_context):
    user, tender, tender_item, supplier = sourcing_context
    rfq = create_rfq(
        actor=user,
        data={
            "tender": tender,
            "title": "Patient monitor sourcing",
            "response_deadline": timezone.now() + timedelta(days=7),
        },
        item_data=[{"tender_item": tender_item, "requested_quantity": Decimal("10")}],
        suppliers=[supplier],
    )
    rfq = issue_rfq(rfq=rfq, actor=user)
    other = Supplier.objects.create(
        code="SUP-102", legal_name="Uninvited Supplier", status=Supplier.Status.ACTIVE
    )
    with pytest.raises(ValidationError):
        create_quotation_revision(
            actor=user,
            data={
                "rfq": rfq,
                "supplier": other,
                "currency": "USD",
                "quotation_date": timezone.localdate(),
            },
            line_data=[],
        )


@pytest.mark.django_db
def test_rfq_api_returns_nested_scope_and_issues_command(sourcing_context):
    user, tender, tender_item, supplier = sourcing_context
    rfq = create_rfq(
        actor=user,
        data={
            "tender": tender,
            "title": "Patient monitor sourcing",
            "response_deadline": timezone.now() + timedelta(days=7),
        },
        item_data=[{"tender_item": tender_item, "requested_quantity": Decimal("10")}],
        suppliers=[supplier],
    )
    client = APIClient()
    client.force_authenticate(user)

    detail = client.get(f"/api/v1/rfqs/{rfq.id}/")
    assert detail.status_code == 200
    assert detail.data["supplier_count"] == 1
    assert detail.data["item_details"][0]["tender_line_number"] == 1

    issued = client.post(f"/api/v1/rfqs/{rfq.id}/issue/", {}, format="json")
    assert issued.status_code == 200
    assert issued.data["status"] == Rfq.Status.ISSUED

    comparison = client.get(f"/api/v1/rfqs/{rfq.id}/comparison/")
    assert comparison.status_code == 200
    assert comparison.data["rows"][0]["offers"] == []
