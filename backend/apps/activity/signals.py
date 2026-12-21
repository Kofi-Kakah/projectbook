from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.projects.models import ProjectActivity
from apps.tasks.models import TaskActivity

from .services import record_activity


@receiver(post_save, sender=ProjectActivity)
def audit_project_activity(sender, instance, created, **kwargs):
    if not created:
        return
    record_activity(
        organization=instance.project.organization,
        actor=instance.actor,
        action=instance.action,
        target_type='project',
        target_id=instance.project_id,
        project=instance.project,
        changes=instance.changes,
    )


@receiver(post_save, sender=TaskActivity)
def audit_task_activity(sender, instance, created, **kwargs):
    if not created:
        return
    project = instance.task.project
    record_activity(
        organization=project.organization,
        actor=instance.actor,
        action=instance.action,
        target_type='task',
        target_id=instance.task_id,
        project=project,
        task=instance.task,
        changes=instance.changes,
    )
