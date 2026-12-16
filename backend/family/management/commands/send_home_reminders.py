
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from family.models import Asset
from family.notification_services import generate_maintenance_notifications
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
        result = generate_maintenance_notifications(
            family_id=family_id,
            today=today,
        )
        return result['notifications_created']


    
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
