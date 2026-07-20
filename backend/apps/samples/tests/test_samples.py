from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.customers.models import Customer
from apps.identity.models import User
from apps.samples.models import SampleRequest
from apps.samples.services import create_sample, transition_sample
from apps.tenders.models import Tender, TenderItem


@pytest.fixture
def sample_context(db):
    user = User.objects.create_superuser(
        email="sample@example.com", password="test", display_name="Sample Owner"
    )
    customer = Customer.objects.create(code="SAMPLE", legal_name="Sample Customer", status="active")
    tender = Tender.objects.create(
        number="TND-SAMPLE-1",
        title="Sample tender",
        customer=customer,
        source="portal",
        department="Sales",
        category="Medical",
        submission_deadline=timezone.now() + timedelta(days=10),
        owner=user,
    )
    item = TenderItem.objects.create(
        tender=tender,
        line_number=1,
        description="Evaluation unit",
        quantity=Decimal("2"),
        unit_of_measure="each",
        status=TenderItem.Status.APPROVED,
    )
    return user, tender, item


@pytest.mark.django_db
def test_sample_lifecycle_preserves_history(sample_context):
    user, tender, item = sample_context
    sample = create_sample(
        actor=user,
        validated_data={
            "tender": tender,
            "tender_item": item,
            "quantity": Decimal("1"),
            "purpose": "Client test",
        },
    )
    for target in [
        SampleRequest.Status.APPROVED,
        SampleRequest.Status.PREPARED,
        SampleRequest.Status.DISPATCHED,
        SampleRequest.Status.DELIVERED,
    ]:
        sample = transition_sample(sample=sample, actor=user, target_status=target)
    with pytest.raises(ValidationError):
        transition_sample(sample=sample, actor=user, target_status=SampleRequest.Status.EVALUATED)
    sample = transition_sample(
        sample=sample,
        actor=user,
        target_status=SampleRequest.Status.EVALUATED,
        evaluation_result=SampleRequest.EvaluationResult.ACCEPTED,
        evaluation_notes="Accepted by client",
    )
    sample = transition_sample(sample=sample, actor=user, target_status=SampleRequest.Status.COMPLETED)
    assert sample.status == SampleRequest.Status.COMPLETED
    assert sample.status_history.count() == 7


@pytest.mark.django_db
def test_sample_item_must_belong_to_tender(sample_context):
    user, tender, item = sample_context
    other = Tender.objects.create(
        number="TND-SAMPLE-2",
        title="Other",
        customer=tender.customer,
        source="portal",
        department="Sales",
        category="Medical",
        submission_deadline=timezone.now() + timedelta(days=10),
        owner=user,
    )
    with pytest.raises(ValidationError):
        create_sample(
            actor=user,
            validated_data={
                "tender": other,
                "tender_item": item,
                "quantity": Decimal("1"),
                "purpose": "Mismatch",
            },
        )
