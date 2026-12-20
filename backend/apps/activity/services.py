from .models import Activity


def record_activity(
    *,
    organization,
    actor,
    action,
    target_type,
    target_id=None,
    project=None,
    task=None,
    changes=None,
):
    if task is not None and project is None:
        project = task.project
    return Activity.objects.create(
        organization=organization,
        project=project,
        task=task,
        actor=actor,
        action=action,
        target_type=target_type,
        target_id=target_id,
        changes=changes or {},
    )
