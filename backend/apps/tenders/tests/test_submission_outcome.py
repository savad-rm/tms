from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.customers.models import Customer
from apps.identity.models import User
from apps.proposals.models import CommercialProposal, TechnicalProposal
from apps.tenders.models import Tender, TenderOutcome
from apps.tenders.services import record_outcome, submit_tender, transition_tender


@pytest.fixture
def submission_context(db):
    user = User.objects.create_superuser(
        email="submit@example.com", password="test", display_name="Submit Owner"
    )
    customer = Customer.objects.create(code="SUBMIT", legal_name="Submission Customer", status="active")
    tender = Tender.objects.create(
        number="TND-SUBMIT-1",
        title="Submission tender",
        customer=customer,
        source="portal",
        department="Sales",
        category="Medical",
        submission_deadline=timezone.now() + timedelta(days=10),
        owner=user,
        status=Tender.Status.READY_FOR_SUBMISSION,
    )
    commercial = CommercialProposal.objects.create(
        tender=tender,
        version=1,
        revision_reason="Final",
        currency="USD",
        status="locked",
    )
    technical = TechnicalProposal.objects.create(
        tender=tender,
        version=1,
        revision_reason="Final",
        scope_of_supply="Full scope",
        status="locked",
    )
    return user, tender, commercial, technical


@pytest.mark.django_db
def test_controlled_submission_and_award(submission_context):
    user, tender, commercial, technical = submission_context
    submission = submit_tender(
        tender=tender,
        actor=user,
        commercial_proposal=commercial,
        technical_proposal=technical,
        channel="customer portal",
        acknowledgement_reference="ACK-1",
    )
    assert submission.package_manifest["commercial_proposal"]["version"] == 1
    tender.refresh_from_db()
    assert tender.status == Tender.Status.SUBMITTED
    tender = transition_tender(
        tender=tender,
        actor=user,
        target_status=Tender.Status.CLIENT_EVALUATION,
    )
    outcome = record_outcome(
        tender=tender,
        actor=user,
        decision=TenderOutcome.Decision.AWARDED,
        decision_date=timezone.localdate(),
        award_value=Decimal("125000"),
        currency="USD",
        awarded_scope="Supply and commissioning",
    )
    assert outcome.decision == TenderOutcome.Decision.AWARDED
    tender.refresh_from_db()
    assert tender.status == Tender.Status.AWARDED


@pytest.mark.django_db
def test_non_award_requires_reason_and_closes_branch(submission_context):
    user, tender, commercial, technical = submission_context
    submit_tender(
        tender=tender,
        actor=user,
        commercial_proposal=commercial,
        technical_proposal=technical,
        channel="email",
    )
    tender.refresh_from_db()
    tender = transition_tender(tender=tender, actor=user, target_status=Tender.Status.CLIENT_EVALUATION)
    with pytest.raises(ValidationError):
        record_outcome(
            tender=tender,
            actor=user,
            decision=TenderOutcome.Decision.NOT_AWARDED,
            decision_date=timezone.localdate(),
        )
    record_outcome(
        tender=tender,
        actor=user,
        decision=TenderOutcome.Decision.NOT_AWARDED,
        decision_date=timezone.localdate(),
        loss_reason="Price ranking",
    )
    tender.refresh_from_db()
    assert tender.status == Tender.Status.CLOSED
