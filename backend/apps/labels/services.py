from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.audit.services import record_event

from .models import LabelPrintJob, LabelTemplate


def validate_template_definition(data):
    layout = data.get("layout_definition", {})
    variables = data.get("allowed_variables", [])
    if not isinstance(layout, dict):
        raise ValidationError({"layout_definition": "Layout definition must be an object."})
    if not isinstance(variables, list) or any(not isinstance(item, str) for item in variables):
        raise ValidationError({"allowed_variables": "Allowed variables must be a list of names."})


@transaction.atomic
def publish_template(*, template, actor):
    locked = LabelTemplate.objects.select_for_update().get(pk=template.pk)
    if locked.status != LabelTemplate.Status.DRAFT:
        raise ValidationError({"status": "Only draft templates can be published."})
    validate_template_definition(
        {"layout_definition": locked.layout_definition, "allowed_variables": locked.allowed_variables}
    )
    LabelTemplate.objects.filter(code=locked.code, status=LabelTemplate.Status.PUBLISHED).update(
        status=LabelTemplate.Status.RETIRED, updated_at=timezone.now()
    )
    locked.status = LabelTemplate.Status.PUBLISHED
    locked.published_at = timezone.now()
    locked.updated_by = actor
    locked.save(update_fields=["status", "published_at", "updated_by", "updated_at"])
    record_event(actor=actor, action="label_template.published", entity=locked)
    return locked


@transaction.atomic
def queue_print_job(
    *,
    actor,
    template,
    source_type,
    source_id,
    source_version="",
    input_snapshot=None,
    copies=1,
    reprint_of=None,
    reprint_reason="",
):
    if template.status != LabelTemplate.Status.PUBLISHED:
        raise ValidationError({"template": "Only published label templates may be printed."})
    if copies < 1 or copies > settings.TMS_MAX_LABEL_COPIES:
        raise ValidationError({"copies": f"Copies must be between 1 and {settings.TMS_MAX_LABEL_COPIES}."})
    snapshot = input_snapshot or {}
    if not isinstance(snapshot, dict):
        raise ValidationError({"input_snapshot": "Print input must be an object."})
    unexpected = sorted(set(snapshot) - set(template.allowed_variables))
    if unexpected:
        raise ValidationError(
            {"input_snapshot": f"Variables not allowed by template: {', '.join(unexpected)}."}
        )
    if reprint_of and not reprint_reason.strip():
        raise ValidationError({"reprint_reason": "A reprint reason is required."})
    job = LabelPrintJob.objects.create(
        template=template,
        template_version_snapshot=template.version,
        source_type=source_type,
        source_id=source_id,
        source_version=source_version,
        input_snapshot=snapshot,
        copies=copies,
        status=LabelPrintJob.Status.AWAITING_RENDERER,
        reprint_of=reprint_of,
        reprint_reason=reprint_reason,
        created_by=actor,
        updated_by=actor,
    )
    record_event(actor=actor, action="label_print.requested", entity=job, changes={"copies": copies})
    return job
