from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.customers.models import Customer
from apps.identity.models import User
from apps.tenders.models import Tender
from apps.tenders.services import create_tender, transition_tender


@pytest.mark.django_db
def test_create_tender_generates_human_number_and_history():
    user = User.objects.create_user(
        email="sales@example.com", password="test-password", display_name="Sales User"
    )
    customer = Customer.objects.create(code="CUS-001", legal_name="City Hospital", status="active")
    tender = create_tender(
        actor=user,
        validated_data={
            "title": "Patient monitoring equipment",
            "customer": customer,
            "source": "portal",
            "department": "Sales",
            "category": "Medical equipment",
            "submission_deadline": timezone.now() + timedelta(days=10),
            "owner": user,
        },
    )
    assert tender.number.startswith("TND-")
    assert tender.status_history.count() == 1


@pytest.mark.django_db
def test_invalid_transition_is_rejected_without_mutation():
    user = User.objects.create_user(
        email="sales@example.com", password="test-password", display_name="Sales User"
    )
    customer = Customer.objects.create(code="CUS-001", legal_name="City Hospital", status="active")
    tender = Tender.objects.create(
        number="TND-2026-00001",
        title="Tender",
        customer=customer,
        source="email",
        department="Sales",
        category="Medical",
        submission_deadline=timezone.now() + timedelta(days=5),
        owner=user,
    )
    with pytest.raises(ValidationError):
        transition_tender(tender=tender, actor=user, target_status=Tender.Status.SUBMITTED)
    tender.refresh_from_db()
    assert tender.status == Tender.Status.DRAFT
