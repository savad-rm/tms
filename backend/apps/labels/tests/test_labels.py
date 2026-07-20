import uuid

import pytest
from rest_framework.exceptions import ValidationError

from apps.identity.models import User
from apps.labels.models import LabelTemplate
from apps.labels.services import publish_template, queue_print_job


@pytest.mark.django_db
def test_publish_retires_previous_and_print_snapshot_is_fixed():
    user = User.objects.create_superuser(
        email="labels@example.com", password="test", display_name="Label Owner"
    )
    first = LabelTemplate.objects.create(
        code="sample-standard",
        name="Sample standard",
        label_type="sample",
        version=1,
        width_mm=100,
        height_mm=50,
        orientation="landscape",
        layout_definition={"blocks": []},
        allowed_variables=["sample_number"],
        created_by=user,
        updated_by=user,
    )
    publish_template(template=first, actor=user)
    second = LabelTemplate.objects.create(
        code="sample-standard",
        name="Sample standard",
        label_type="sample",
        version=2,
        width_mm=100,
        height_mm=50,
        orientation="landscape",
        layout_definition={"blocks": []},
        allowed_variables=["sample_number"],
        created_by=user,
        updated_by=user,
    )
    second = publish_template(template=second, actor=user)
    first.refresh_from_db()
    assert first.status == LabelTemplate.Status.RETIRED
    job = queue_print_job(
        actor=user,
        template=second,
        source_type="sample",
        source_id=uuid.uuid4(),
        input_snapshot={"sample_number": "S-100"},
        copies=2,
    )
    assert job.template_version_snapshot == 2
    assert job.status == "awaiting_renderer"


@pytest.mark.django_db
def test_reprint_requires_reason_and_template_variables_are_enforced():
    user = User.objects.create_superuser(
        email="reprint@example.com", password="test", display_name="Label Owner"
    )
    template = LabelTemplate.objects.create(
        code="tender",
        name="Tender",
        label_type="tender",
        version=1,
        width_mm=50,
        height_mm=30,
        orientation="portrait",
        layout_definition={},
        allowed_variables=["tender_number"],
    )
    template = publish_template(template=template, actor=user)
    source_id = uuid.uuid4()
    original = queue_print_job(
        actor=user,
        template=template,
        source_type="tender",
        source_id=source_id,
        input_snapshot={"tender_number": "TND-1"},
    )
    with pytest.raises(ValidationError):
        queue_print_job(
            actor=user,
            template=template,
            source_type="tender",
            source_id=source_id,
            input_snapshot={"tender_number": "TND-1"},
            reprint_of=original,
        )
    with pytest.raises(ValidationError):
        queue_print_job(
            actor=user,
            template=template,
            source_type="tender",
            source_id=source_id,
            input_snapshot={"unknown": "value"},
        )
