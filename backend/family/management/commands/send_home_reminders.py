
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from family.models import Maintenance, Asset, Notification
from family.views import sync_asset_warranty_notifications
from users.models import User

class Command(BaseCommand):
    help = 'Generate maintenance and warranty reminders for all families'

    def add_arguments(self, parser):
        parser.add_argument(
            '--family-id',
            type=int,
            help='Generate reminders only for a specific family ID',
        )


    def handle(self, *args, **options):
        today = timezone.localdate()
        family_id = options.get('family_id')

        maintenance_created = self.generate_maintenance_reminders(today, family_id)
        warranty_created = self.generate_warranty_reminders(today, family_id)

        self.stdout.write(
            self.style.SUCCESS(
                'HomeMemory reminder check completed successfully!'
            )
        )
        self.stdout.write(
            f'Maintenance notifications created: {maintenance_created}'
        )
        self.stdout.write(
            f'Warranty notifications created: {warranty_created}'
        )

        
    def generate_maintenance_reminders(self, today, family_id=None):
        reminder_days = {
            30: '30_days',
            7: '7_days',
            3: '3_days',
            1: '1_day',
            0: 'due_today',
        }

        tasks = Maintenance.objects.filter(
            status__in=['pending', 'in_progress']
        )
        
        if family_id is not None:
            tasks = tasks.filter(family_id=family_id)

        tasks = tasks.select_related('family', 'asset', 'asset__owner')

        created_count = 0

        for task in tasks:
            days_until_due = (task.due_date - today).days

            if days_until_due in reminder_days:
                stage = reminder_days[days_until_due]
            elif days_until_due < 0:
                stage = 'overdue'
            else:
                continue

            if task.asset.ownership_type == 'shared':
                recipients = User.objects.filter(family=task.family)
            elif task.asset.owner:
                recipients = User.objects.filter(id=task.asset.owner_id)
            else:
                continue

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

            for recipient in recipients:
                notification, created = Notification.objects.get_or_create(
                    maintenance=task,
                    recipient=recipient,
                    reminder_stage=stage,
                    defaults={
                        'family': task.family,
                        'title': title,
                        'message': message,
                        'notification_type': 'maintenance',
                    },
                )

                if created:
                    created_count += 1

        return created_count


    
    def generate_warranty_reminders(self, today, family_id=None):
        last_day = today + timedelta(days=30)

        assets = Asset.objects.filter(
            warranty_expiry__gte=today,
            warranty_expiry__lte=last_day,
        )
        if family_id is not None:
            assets = assets.filter(family_id=family_id)

        assets = assets.select_related('family', 'owner')

        created_count = 0
        members_by_family = {}

        for asset in assets:
            if asset.ownership_type == 'shared' and asset.family_id not in members_by_family:
                members_by_family[asset.family_id] = list(
                    User.objects.filter(family_id=asset.family_id)
                )

            created_count += sync_asset_warranty_notifications(
                asset,
                include_expired=False,
                today=today,
                family_members=members_by_family.get(asset.family_id),
            )

        return created_count
