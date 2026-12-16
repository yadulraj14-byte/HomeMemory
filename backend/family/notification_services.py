from django.db import IntegrityError, transaction
from django.utils import timezone

from users.models import User
from .models import Maintenance, Notification

MAINTENANCE_REMINDER_DAYS = {
    30: '30_days',
    7: '7_days',
    3: '3_days',
    1: '1_day',
    0: 'due_today',
}


def get_maintenance_recipients(task, *, family_members=None):
    """Return eligible recipients inside the task's family based on asset ownership."""
    if task.asset.ownership_type == 'personal':
        owner = task.asset.owner
        if owner and owner.family_id == task.family_id:
            return [owner]
        return []

    if family_members is None:
        return list(User.objects.filter(family_id=task.family_id))
    return [member for member in family_members if member.family_id == task.family_id]


def create_maintenance_notification_safely(
    *,
    maintenance,
    recipient,
    reminder_stage,
    family,
    title,
    message,
):
    """Create a maintenance notification safely under concurrent unique-constraint races."""
    try:
        with transaction.atomic():
            return Notification.objects.get_or_create(
                maintenance=maintenance,
                recipient=recipient,
                reminder_stage=reminder_stage,
                defaults={
                    'family': family,
                    'title': title,
                    'message': message,
                    'notification_type': 'maintenance',
                },
            )
    except IntegrityError:
        existing = Notification.objects.filter(
            maintenance=maintenance,
            recipient=recipient,
            reminder_stage=reminder_stage,
        ).first()
        if existing is not None:
            return existing, False
        raise


def _build_maintenance_reminder_spec(task, today):
    days_until_due = (task.due_date - today).days

    if days_until_due in MAINTENANCE_REMINDER_DAYS:
        stage = MAINTENANCE_REMINDER_DAYS[days_until_due]
    elif days_until_due < 0:
        stage = 'overdue'
    else:
        return None

    title = f'Maintenance Reminder: {task.title}'
    if stage == 'overdue':
        message = (
            f'{task.title} was due on {task.due_date} '
            'and is still incomplete.'
        )
    elif stage == 'due_today':
        message = f'{task.title} is due today.'
    else:
        message = (
            f'{task.title} is due in {days_until_due} day(s), '
            f'on {task.due_date}.'
        )
    return stage, title, message


def generate_maintenance_notifications(*, family_id=None, today=None):
    """Generate due/overdue maintenance reminder notifications for pending/in-progress tasks."""
    today = today or timezone.localdate()

    tasks_qs = Maintenance.objects.filter(status__in=['pending', 'in_progress'])
    if family_id is not None:
        tasks_qs = tasks_qs.filter(family_id=family_id)

    tasks = list(tasks_qs.select_related('family', 'asset', 'asset__owner'))
    members_by_family = {}
    created_count = 0

    for task in tasks:
        spec = _build_maintenance_reminder_spec(task, today)
        if spec is None:
            continue

        stage, title, message = spec

        if (
            task.asset.ownership_type != 'personal'
            and task.family_id not in members_by_family
        ):
            members_by_family[task.family_id] = list(
                User.objects.filter(family_id=task.family_id)
            )

        recipients = get_maintenance_recipients(
            task,
            family_members=members_by_family.get(task.family_id),
        )

        for recipient in recipients:
            _, created = create_maintenance_notification_safely(
                maintenance=task,
                recipient=recipient,
                reminder_stage=stage,
                family=task.family,
                title=title,
                message=message,
            )
            if created:
                created_count += 1

    return {
        'tasks_checked': len(tasks),
        'notifications_created': created_count,
    }

