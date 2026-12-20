from django.db import migrations


def backfill_activity_feed(apps, schema_editor):
    Activity = apps.get_model('activity', 'Activity')
    ProjectActivity = apps.get_model('projects', 'ProjectActivity')
    TaskActivity = apps.get_model('tasks', 'TaskActivity')
    database = schema_editor.connection.alias
    pending = []

    for event in ProjectActivity.objects.using(database).select_related(
        'project',
    ).iterator(chunk_size=500):
        pending.append(Activity(
            organization_id=event.project.organization_id,
            project_id=event.project_id,
            actor_id=event.actor_id,
            action=event.action,
            target_type='project',
            target_id=event.project_id,
            changes=event.changes,
            created_at=event.created_at,
            updated_at=event.updated_at,
        ))
        if len(pending) == 500:
            Activity.objects.using(database).bulk_create(pending)
            pending.clear()

    for event in TaskActivity.objects.using(database).select_related(
        'task__project',
    ).iterator(chunk_size=500):
        pending.append(Activity(
            organization_id=event.task.project.organization_id,
            project_id=event.task.project_id,
            task_id=event.task_id,
            actor_id=event.actor_id,
            action=event.action,
            target_type='task',
            target_id=event.task_id,
            changes=event.changes,
            created_at=event.created_at,
            updated_at=event.updated_at,
        ))
        if len(pending) == 500:
            Activity.objects.using(database).bulk_create(pending)
            pending.clear()

    if pending:
        Activity.objects.using(database).bulk_create(pending)


class Migration(migrations.Migration):
    dependencies = [('activity', '0001_initial')]

    operations = [
        migrations.RunPython(
            backfill_activity_feed,
            reverse_code=migrations.RunPython.noop,
        ),
    ]
