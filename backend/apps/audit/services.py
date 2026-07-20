from .models import AuditEvent


def record_event(*, actor, action, entity, changes=None, context=None):
    return AuditEvent.objects.create(
        actor=actor if actor and actor.is_authenticated else None,
        action=action,
        entity_type=entity._meta.label,
        entity_id=entity.pk,
        changes=changes or {},
        context=context or {},
    )
