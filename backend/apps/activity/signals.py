from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.projects.models import ProjectActivity
from apps.tasks.models import TaskActivity

from .models import Activity


@receiver(post_save, sender=ProjectActivity)
def add_project_activity_to_feed(sender, instance, created, **kwargs):
    if not created:
        return
    Activity.objects.create(
        organization=instance.project.organization,
        project=instance.project,
        actor=instance.actor,
        action=instance.action,
        target_type='project',
        target_id=instance.project_id,
        changes=instance.changes,
    )


@receiver(post_save, sender=TaskActivity)
def add_task_activity_to_feed(sender, instance, created, **kwargs):
    if not created:
        return
    Activity.objects.create(
        organization=instance.task.project.organization,
        project=instance.task.project,
        task=instance.task,
        actor=instance.actor,
        action=instance.action,
        target_type='task',
        target_id=instance.task_id,
        changes=instance.changes,
    )
