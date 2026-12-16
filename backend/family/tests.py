from datetime import timedelta

from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from decimal import Decimal

from users.models import User
from .models import (
    Asset,
    Expense,
    Family,
    FamilyInvitation,
    FamilyJoinRequest,
    Maintenance,
    Notification,
)


class MaintenancePermissionTests(APITestCase):
    def setUp(self):
        self.today = timezone.localdate()

        self.family_a = Family.objects.create(name='Family A')
        self.family_b = Family.objects.create(name='Family B')

        self.father = User.objects.create_user(
            username='father_a',
            password='Password123!',
            family=self.family_a,
            family_role='father',
            is_family_admin=True,
        )
        self.son = User.objects.create_user(
            username='son_a',
            password='Password123!',
            family=self.family_a,
            family_role='son',
            is_family_admin=False,
        )
        self.daughter = User.objects.create_user(
            username='daughter_a',
            password='Password123!',
            family=self.family_a,
            family_role='daughter',
            is_family_admin=False,
        )
        self.outsider = User.objects.create_user(
            username='father_b',
            password='Password123!',
            family=self.family_b,
            family_role='father',
            is_family_admin=True,
        )
        self.nofamily_user = User.objects.create_user(
            username='nofam',
            password='Password123!',
            family=None,
            family_role='son',
            is_family_admin=False,
        )

        self.daughter_asset = Asset.objects.create(
            family=self.family_a,
            ownership_type='personal',
            owner=self.daughter,
            purchased_by=self.daughter,
            name='Daughter Laptop',
            category='electronics',
        )
        self.son_asset = Asset.objects.create(
            family=self.family_a,
            ownership_type='personal',
            owner=self.son,
            purchased_by=self.son,
            name='Son Bike',
            category='vehicles',
        )
        self.father_asset = Asset.objects.create(
            family=self.family_a,
            ownership_type='personal',
            owner=self.father,
            purchased_by=self.father,
            name='Father Watch',
            category='other',
        )
        self.shared_asset = Asset.objects.create(
            family=self.family_a,
            ownership_type='shared',
            owner=None,
            purchased_by=self.father,
            name='Living Room TV',
            category='electronics',
        )
        self.shared_asset_2 = Asset.objects.create(
            family=self.family_a,
            ownership_type='shared',
            owner=None,
            purchased_by=self.father,
            name='Kitchen Fridge',
            category='appliances',
        )
        self.family_b_asset = Asset.objects.create(
            family=self.family_b,
            ownership_type='shared',
            owner=None,
            purchased_by=self.outsider,
            name='Family B Fridge',
            category='appliances',
        )

        self.daughter_task = Maintenance.objects.create(
            family=self.family_a,
            asset=self.daughter_asset,
            title='Clean Laptop Fan',
            due_date=self.today + timedelta(days=3),
            status='pending',
            created_by=self.daughter,
        )
        self.shared_task = Maintenance.objects.create(
            family=self.family_a,
            asset=self.shared_asset,
            title='TV Firmware Check',
            due_date=self.today + timedelta(days=7),
            status='pending',
            created_by=self.son,
        )

    def test_personal_owner_can_create_edit_complete_and_delete_own_task(self):
        self.client.force_authenticate(user=self.daughter)

        create_res = self.client.post(
            '/api/families/maintenance/',
            {
                'asset': self.daughter_asset.id,
                'title': 'Keyboard Replacement',
                'due_date': str(self.today + timedelta(days=5)),
                'cost': '1200.00',
            },
            format='json',
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        task_id = create_res.data['id']

        patch_res = self.client.patch(
            f'/api/families/maintenance/{task_id}/',
            {'status': 'completed', 'title': 'Keyboard Replaced'},
            format='json',
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data['status'], 'completed')

        delete_res = self.client.delete(f'/api/families/maintenance/{task_id}/')
        self.assertEqual(delete_res.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Maintenance.objects.filter(id=task_id).exists())

    def test_other_family_member_blocked_on_personal_asset_maintenance(self):
        self.client.force_authenticate(user=self.son)

        create_res = self.client.post(
            '/api/families/maintenance/',
            {
                'asset': self.daughter_asset.id,
                'title': 'Unauthorized Task',
                'due_date': str(self.today + timedelta(days=2)),
            },
            format='json',
        )
        self.assertEqual(create_res.status_code, status.HTTP_403_FORBIDDEN)

        patch_res = self.client.patch(
            f'/api/families/maintenance/{self.daughter_task.id}/',
            {'status': 'completed'},
            format='json',
        )
        self.assertEqual(patch_res.status_code, status.HTTP_403_FORBIDDEN)

        delete_res = self.client.delete(
            f'/api/families/maintenance/{self.daughter_task.id}/'
        )
        self.assertEqual(delete_res.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(Maintenance.objects.filter(id=self.daughter_task.id).exists())

    def test_family_admin_blocked_on_other_members_personal_asset_maintenance(self):
        self.client.force_authenticate(user=self.father)

        create_res = self.client.post(
            '/api/families/maintenance/',
            {
                'asset': self.daughter_asset.id,
                'title': 'Admin Override Attempt',
                'due_date': str(self.today + timedelta(days=4)),
            },
            format='json',
        )
        self.assertEqual(create_res.status_code, status.HTTP_403_FORBIDDEN)

        patch_res = self.client.patch(
            f'/api/families/maintenance/{self.daughter_task.id}/',
            {'title': 'Edited by Admin'},
            format='json',
        )
        self.assertEqual(patch_res.status_code, status.HTTP_403_FORBIDDEN)

        delete_res = self.client.delete(
            f'/api/families/maintenance/{self.daughter_task.id}/'
        )
        self.assertEqual(delete_res.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(Maintenance.objects.filter(id=self.daughter_task.id).exists())

        # Admin can still manage their own personal asset task
        own_create = self.client.post(
            '/api/families/maintenance/',
            {
                'asset': self.father_asset.id,
                'title': 'Watch Battery',
                'due_date': str(self.today + timedelta(days=10)),
            },
            format='json',
        )
        self.assertEqual(own_create.status_code, status.HTTP_201_CREATED)

    def test_shared_asset_maintenance_permissions(self):
        # Non-admin member creates and edits shared task
        self.client.force_authenticate(user=self.son)
        create_res = self.client.post(
            '/api/families/maintenance/',
            {
                'asset': self.shared_asset.id,
                'title': 'TV Wall Mount Check',
                'due_date': str(self.today + timedelta(days=7)),
            },
            format='json',
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        created_id = create_res.data['id']

        patch_res = self.client.patch(
            f'/api/families/maintenance/{created_id}/',
            {'status': 'in_progress'},
            format='json',
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)

        # Non-admin cannot delete shared asset task
        non_admin_del = self.client.delete(f'/api/families/maintenance/{created_id}/')
        self.assertEqual(non_admin_del.status_code, status.HTTP_403_FORBIDDEN)

        # Admin can delete shared asset task
        self.client.force_authenticate(user=self.father)
        admin_del = self.client.delete(f'/api/families/maintenance/{created_id}/')
        self.assertEqual(admin_del.status_code, status.HTTP_204_NO_CONTENT)

    def test_task_asset_reassignment_rules(self):
        # Son cannot reassign shared task onto daughter's personal asset
        self.client.force_authenticate(user=self.son)
        res_shared_to_other_personal = self.client.patch(
            f'/api/families/maintenance/{self.shared_task.id}/',
            {'asset': self.daughter_asset.id},
            format='json',
        )
        self.assertEqual(res_shared_to_other_personal.status_code, status.HTTP_403_FORBIDDEN)

        # Admin cannot reassign shared task onto daughter's personal asset either
        self.client.force_authenticate(user=self.father)
        res_admin_shared_to_daughter = self.client.patch(
            f'/api/families/maintenance/{self.shared_task.id}/',
            {'asset': self.daughter_asset.id},
            format='json',
        )
        self.assertEqual(res_admin_shared_to_daughter.status_code, status.HTTP_403_FORBIDDEN)

        # Daughter cannot reassign her personal task onto son's personal asset
        self.client.force_authenticate(user=self.daughter)
        res_personal_to_other_personal = self.client.patch(
            f'/api/families/maintenance/{self.daughter_task.id}/',
            {'asset': self.son_asset.id},
            format='json',
        )
        self.assertEqual(
            res_personal_to_other_personal.status_code, status.HTTP_403_FORBIDDEN
        )

        # Son can reassign shared task to another shared asset
        self.client.force_authenticate(user=self.son)
        res_shared_to_shared = self.client.patch(
            f'/api/families/maintenance/{self.shared_task.id}/',
            {'asset': self.shared_asset_2.id},
            format='json',
        )
        self.assertEqual(res_shared_to_shared.status_code, status.HTTP_200_OK)

    def test_cross_family_and_no_family_isolation(self):
        self.client.force_authenticate(user=self.outsider)

        list_res = self.client.get('/api/families/maintenance/')
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_res.data), 0)

        detail_res = self.client.get(
            f'/api/families/maintenance/{self.shared_task.id}/'
        )
        self.assertEqual(detail_res.status_code, status.HTTP_404_NOT_FOUND)

        patch_res = self.client.patch(
            f'/api/families/maintenance/{self.shared_task.id}/',
            {'title': 'Cross Family Hack'},
            format='json',
        )
        self.assertEqual(patch_res.status_code, status.HTTP_404_NOT_FOUND)

        create_cross = self.client.post(
            '/api/families/maintenance/',
            {
                'asset': self.shared_asset.id,
                'title': 'Cross Family Asset Link',
                'due_date': str(self.today + timedelta(days=2)),
            },
            format='json',
        )
        self.assertEqual(create_cross.status_code, status.HTTP_400_BAD_REQUEST)

        # User without a family
        self.client.force_authenticate(user=self.nofamily_user)
        nofam_list = self.client.get('/api/families/maintenance/')
        self.assertEqual(nofam_list.status_code, status.HTTP_200_OK)
        self.assertEqual(len(nofam_list.data), 0)

        nofam_post = self.client.post(
            '/api/families/maintenance/',
            {
                'asset': self.shared_asset.id,
                'title': 'No Family Task',
                'due_date': str(self.today + timedelta(days=2)),
            },
            format='json',
        )
        # Serializer validate_asset runs before perform_create when user has no family
        self.assertEqual(nofam_post.status_code, status.HTTP_400_BAD_REQUEST)

    def test_notifications_reminders_and_dashboard_counts(self):
        self.client.force_authenticate(user=self.daughter)
        res = self.client.post(
            '/api/families/maintenance/',
            {
                'asset': self.daughter_asset.id,
                'title': 'Thermal Paste Service',
                'due_date': str(self.today + timedelta(days=1)),
            },
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        task_id = res.data['id']

        # Immediate creation notification sent only to personal asset owner
        created_notifs = Notification.objects.filter(
            maintenance_id=task_id, reminder_stage='created'
        )
        self.assertEqual(created_notifs.count(), 1)
        self.assertEqual(created_notifs.first().recipient_id, self.daughter.id)

        # Reminder generator & management command create 1_day / 3_days / 7_days without duplicates
        gen_res = self.client.post('/api/families/maintenance-alerts/generate/')
        self.assertEqual(gen_res.status_code, status.HTTP_200_OK)
        call_command('send_home_reminders', family_id=self.family_a.id)
        self.assertEqual(
            Notification.objects.filter(
                maintenance_id=task_id, reminder_stage='1_day'
            ).count(),
            1,
        )

        # Dashboard counts remain accurate
        dash_res = self.client.get('/api/families/dashboard/')
        self.assertEqual(dash_res.status_code, status.HTTP_200_OK)
        self.assertEqual(dash_res.data['pending_maintenance'], 3)
        self.assertEqual(dash_res.data['completed_maintenance'], 0)
        self.assertEqual(dash_res.data['upcoming_maintenance'], 3)



class ExpensePermissionTests(APITestCase):
    def setUp(self):
        self.today = timezone.localdate()

        self.family_a = Family.objects.create(name='Expense Family A')
        self.family_b = Family.objects.create(name='Expense Family B')

        self.father = User.objects.create_user(
            username='exp_father_a',
            password='Password123!',
            family=self.family_a,
            family_role='father',
            is_family_admin=True,
        )
        self.son = User.objects.create_user(
            username='exp_son_a',
            password='Password123!',
            family=self.family_a,
            family_role='son',
            is_family_admin=False,
        )
        self.daughter = User.objects.create_user(
            username='exp_daughter_a',
            password='Password123!',
            family=self.family_a,
            family_role='daughter',
            is_family_admin=False,
        )
        self.outsider = User.objects.create_user(
            username='exp_father_b',
            password='Password123!',
            family=self.family_b,
            family_role='father',
            is_family_admin=True,
        )
        self.nofamily_user = User.objects.create_user(
            username='exp_nofam',
            password='Password123!',
            family=None,
            family_role='son',
            is_family_admin=False,
        )

        self.father_expense = Expense.objects.create(
            family=self.family_a,
            title='Electricity Bill',
            category='utilities',
            amount=Decimal('2000.00'),
            expense_date=self.today,
            paid_by=self.father,
        )
        self.son_expense = Expense.objects.create(
            family=self.family_a,
            title='Internet Recharge',
            category='utilities',
            amount=Decimal('800.00'),
            expense_date=self.today,
            paid_by=self.son,
        )

    def test_any_family_member_can_list_and_create_expenses(self):
        self.client.force_authenticate(user=self.daughter)

        list_res = self.client.get('/api/families/expenses/')
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_res.data), 2)

        # Default payer is logged-in user
        create_default = self.client.post(
            '/api/families/expenses/',
            {
                'title': 'Groceries Run',
                'category': 'groceries',
                'amount': '450.50',
                'expense_date': str(self.today),
            },
            format='json',
        )
        self.assertEqual(create_default.status_code, status.HTTP_201_CREATED)
        self.assertEqual(create_default.data['paid_by'], self.daughter.id)

        # Any member can select another same-family payer on create
        create_for_other = self.client.post(
            '/api/families/expenses/',
            {
                'title': 'Plumbing Fix',
                'category': 'repairs',
                'amount': '300.00',
                'expense_date': str(self.today),
                'paid_by': self.father.id,
            },
            format='json',
        )
        self.assertEqual(create_for_other.status_code, status.HTTP_201_CREATED)
        self.assertEqual(create_for_other.data['paid_by'], self.father.id)

    def test_edit_permissions_for_payer_non_admin_and_admin(self):
        # Payer (Son) can edit his own expense
        self.client.force_authenticate(user=self.son)
        own_patch = self.client.patch(
            f'/api/families/expenses/{self.son_expense.id}/',
            {'title': 'Fiber Plan', 'amount': '900.00'},
            format='json',
        )
        self.assertEqual(own_patch.status_code, status.HTTP_200_OK)
        self.assertEqual(own_patch.data['title'], 'Fiber Plan')

        # Non-admin (Son) cannot edit Father's expense
        other_patch = self.client.patch(
            f'/api/families/expenses/{self.father_expense.id}/',
            {'title': 'Tampered Bill'},
            format='json',
        )
        self.assertEqual(other_patch.status_code, status.HTTP_403_FORBIDDEN)

        # Non-admin (Daughter) cannot edit Son's expense
        self.client.force_authenticate(user=self.daughter)
        daughter_patch = self.client.patch(
            f'/api/families/expenses/{self.son_expense.id}/',
            {'amount': '1.00'},
            format='json',
        )
        self.assertEqual(daughter_patch.status_code, status.HTTP_403_FORBIDDEN)

        # Admin (Father) can edit Son's expense
        self.client.force_authenticate(user=self.father)
        admin_patch = self.client.patch(
            f'/api/families/expenses/{self.son_expense.id}/',
            {'title': 'Home Fiber Plan'},
            format='json',
        )
        self.assertEqual(admin_patch.status_code, status.HTTP_200_OK)
        self.assertEqual(admin_patch.data['title'], 'Home Fiber Plan')

    def test_delete_permissions_admin_only(self):
        # Non-admin cannot delete another member's expense or their own paid expense
        self.client.force_authenticate(user=self.son)
        del_other = self.client.delete(
            f'/api/families/expenses/{self.father_expense.id}/'
        )
        self.assertEqual(del_other.status_code, status.HTTP_403_FORBIDDEN)

        del_own = self.client.delete(
            f'/api/families/expenses/{self.son_expense.id}/'
        )
        self.assertEqual(del_own.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(Expense.objects.filter(id=self.son_expense.id).exists())

        # Admin can delete any family expense
        self.client.force_authenticate(user=self.father)
        admin_del_son = self.client.delete(
            f'/api/families/expenses/{self.son_expense.id}/'
        )
        self.assertEqual(admin_del_son.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Expense.objects.filter(id=self.son_expense.id).exists())

        admin_del_father = self.client.delete(
            f'/api/families/expenses/{self.father_expense.id}/'
        )
        self.assertEqual(admin_del_father.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Expense.objects.filter(id=self.father_expense.id).exists())

    def test_cross_family_and_no_family_expense_isolation(self):
        self.client.force_authenticate(user=self.outsider)

        list_res = self.client.get('/api/families/expenses/')
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_res.data), 0)

        for method in ('get', 'patch', 'delete'):
            res = getattr(self.client, method)(
                f'/api/families/expenses/{self.father_expense.id}/',
                {'title': 'Hack'} if method == 'patch' else None,
                format='json',
            )
            self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

        cross_payer_create = self.client.post(
            '/api/families/expenses/',
            {
                'title': 'Cross Family Payer',
                'category': 'other',
                'amount': '100.00',
                'expense_date': str(self.today),
                'paid_by': self.father.id,
            },
            format='json',
        )
        self.assertEqual(cross_payer_create.status_code, status.HTTP_400_BAD_REQUEST)

        self.client.force_authenticate(user=self.father)
        cross_payer_patch = self.client.patch(
            f'/api/families/expenses/{self.father_expense.id}/',
            {'paid_by': self.outsider.id},
            format='json',
        )
        self.assertEqual(cross_payer_patch.status_code, status.HTTP_400_BAD_REQUEST)

        # User with no family
        self.client.force_authenticate(user=self.nofamily_user)
        nofam_list = self.client.get('/api/families/expenses/')
        self.assertEqual(nofam_list.status_code, status.HTTP_200_OK)
        self.assertEqual(len(nofam_list.data), 0)

        for method in ('get', 'patch', 'delete'):
            res = getattr(self.client, method)(
                f'/api/families/expenses/{self.father_expense.id}/',
                {'title': 'NoFam'} if method == 'patch' else None,
                format='json',
            )
            self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

        nofam_create = self.client.post(
            '/api/families/expenses/',
            {
                'title': 'NoFam Expense',
                'category': 'other',
                'amount': '50.00',
                'expense_date': str(self.today),
            },
            format='json',
        )
        self.assertEqual(nofam_create.status_code, status.HTTP_403_FORBIDDEN)

    def test_dashboard_expense_totals_remain_accurate(self):
        self.client.force_authenticate(user=self.son)
        self.client.post(
            '/api/families/expenses/',
            {
                'title': 'Water Tanker',
                'category': 'utilities',
                'amount': '200.00',
                'expense_date': str(self.today),
            },
            format='json',
        )
        # Unauthorized delete attempt must not affect totals
        self.client.delete(f'/api/families/expenses/{self.father_expense.id}/')

        dash_res = self.client.get('/api/families/dashboard/')
        self.assertEqual(dash_res.status_code, status.HTTP_200_OK)
        self.assertEqual(Decimal(str(dash_res.data['total_expenses'])), Decimal('3000.00'))
        self.assertEqual(dash_res.data['total_expense_records'], 3)



class AssetPermissionTests(APITestCase):
    def setUp(self):
        self.today = timezone.localdate()

        self.family_a = Family.objects.create(name='Asset Family A')
        self.family_b = Family.objects.create(name='Asset Family B')

        self.father = User.objects.create_user(
            username='asset_father_a',
            password='Password123!',
            family=self.family_a,
            family_role='father',
            is_family_admin=True,
        )
        self.son = User.objects.create_user(
            username='asset_son_a',
            password='Password123!',
            family=self.family_a,
            family_role='son',
            is_family_admin=False,
        )
        self.daughter = User.objects.create_user(
            username='asset_daughter_a',
            password='Password123!',
            family=self.family_a,
            family_role='daughter',
            is_family_admin=False,
        )
        self.outsider = User.objects.create_user(
            username='asset_father_b',
            password='Password123!',
            family=self.family_b,
            family_role='father',
            is_family_admin=True,
        )
        self.nofamily_user = User.objects.create_user(
            username='asset_nofam',
            password='Password123!',
            family=None,
            family_role='son',
            is_family_admin=False,
        )

        self.daughter_asset = Asset.objects.create(
            family=self.family_a,
            ownership_type='personal',
            owner=self.daughter,
            purchased_by=self.daughter,
            name='Daughter Tablet',
            category='electronics',
        )
        self.father_asset = Asset.objects.create(
            family=self.family_a,
            ownership_type='personal',
            owner=self.father,
            purchased_by=self.father,
            name='Father Camera',
            category='electronics',
        )
        self.shared_asset = Asset.objects.create(
            family=self.family_a,
            ownership_type='shared',
            owner=None,
            purchased_by=self.father,
            name='Family Microwave',
            category='appliances',
        )
        self.family_b_asset = Asset.objects.create(
            family=self.family_b,
            ownership_type='shared',
            owner=None,
            purchased_by=self.outsider,
            name='Outsider TV',
            category='electronics',
        )

    def test_list_and_view_family_assets_including_personal(self):
        self.client.force_authenticate(user=self.son)

        list_res = self.client.get('/api/families/assets/')
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_res.data), 3)

        detail_res = self.client.get(f'/api/families/assets/{self.daughter_asset.id}/')
        self.assertEqual(detail_res.status_code, status.HTTP_200_OK)
        self.assertEqual(detail_res.data['name'], 'Daughter Tablet')

    def test_personal_and_shared_asset_creation_permissions(self):
        # Non-admin creates personal asset for self (default & explicit self)
        self.client.force_authenticate(user=self.son)
        own_create = self.client.post(
            '/api/families/assets/',
            {
                'name': 'Son Headphones',
                'category': 'electronics',
                'ownership_type': 'personal',
                'family': self.family_b.id,
            },
            format='json',
        )
        self.assertEqual(own_create.status_code, status.HTTP_201_CREATED)
        self.assertEqual(own_create.data['owner'], self.son.id)
        self.assertEqual(own_create.data['family'], self.family_a.id)

        # Non-admin cannot create personal asset for another family member
        other_create = self.client.post(
            '/api/families/assets/',
            {
                'name': 'Injected Asset',
                'category': 'electronics',
                'ownership_type': 'personal',
                'owner': self.daughter.id,
            },
            format='json',
        )
        self.assertEqual(other_create.status_code, status.HTTP_403_FORBIDDEN)

        # Any family member can create a shared asset
        shared_create = self.client.post(
            '/api/families/assets/',
            {
                'name': 'Hallway Router',
                'category': 'electronics',
                'ownership_type': 'shared',
                'owner': None,
            },
            format='json',
        )
        self.assertEqual(shared_create.status_code, status.HTTP_201_CREATED)
        self.assertIsNone(shared_create.data['owner'])
        self.assertEqual(shared_create.data['ownership_type'], 'shared')

        # Admin can create a personal asset assigned to another same-family member
        self.client.force_authenticate(user=self.father)
        admin_assign = self.client.post(
            '/api/families/assets/',
            {
                'name': 'Gift Kindle',
                'category': 'electronics',
                'ownership_type': 'personal',
                'owner': self.daughter.id,
                'purchased_by': self.father.id,
            },
            format='json',
        )
        self.assertEqual(admin_assign.status_code, status.HTTP_201_CREATED)
        self.assertEqual(admin_assign.data['owner'], self.daughter.id)
        self.assertEqual(admin_assign.data['purchased_by'], self.father.id)

    def test_personal_asset_edit_and_delete_permissions(self):
        # Owner edits ordinary details
        self.client.force_authenticate(user=self.daughter)
        owner_edit = self.client.patch(
            f'/api/families/assets/{self.daughter_asset.id}/',
            {'brand': 'Samsung', 'notes': 'Updated case'},
            format='json',
        )
        self.assertEqual(owner_edit.status_code, status.HTTP_200_OK)
        self.assertEqual(owner_edit.data['brand'], 'Samsung')

        # Another member cannot edit or delete personal asset
        self.client.force_authenticate(user=self.son)
        son_edit = self.client.patch(
            f'/api/families/assets/{self.daughter_asset.id}/',
            {'name': 'Hijacked'},
            format='json',
        )
        self.assertEqual(son_edit.status_code, status.HTTP_403_FORBIDDEN)

        son_del = self.client.delete(f'/api/families/assets/{self.daughter_asset.id}/')
        self.assertEqual(son_del.status_code, status.HTTP_403_FORBIDDEN)

        # Admin cannot edit or delete another member's personal asset
        self.client.force_authenticate(user=self.father)
        admin_edit = self.client.patch(
            f'/api/families/assets/{self.daughter_asset.id}/',
            {'name': 'Admin Hijack'},
            format='json',
        )
        self.assertEqual(admin_edit.status_code, status.HTTP_403_FORBIDDEN)

        admin_del = self.client.delete(f'/api/families/assets/{self.daughter_asset.id}/')
        self.assertEqual(admin_del.status_code, status.HTTP_403_FORBIDDEN)

        # Personal owner can delete their own asset
        self.client.force_authenticate(user=self.daughter)
        owner_del = self.client.delete(f'/api/families/assets/{self.daughter_asset.id}/')
        self.assertEqual(owner_del.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Asset.objects.filter(id=self.daughter_asset.id).exists())

    def test_shared_asset_edit_and_delete_permissions(self):
        # Any family member can edit ordinary shared asset details
        self.client.force_authenticate(user=self.son)
        son_edit = self.client.patch(
            f'/api/families/assets/{self.shared_asset.id}/',
            {'brand': 'LG', 'notes': '28L convection'},
            format='json',
        )
        self.assertEqual(son_edit.status_code, status.HTTP_200_OK)
        self.assertEqual(son_edit.data['brand'], 'LG')

        # Non-admin cannot delete shared asset
        son_del = self.client.delete(f'/api/families/assets/{self.shared_asset.id}/')
        self.assertEqual(son_del.status_code, status.HTTP_403_FORBIDDEN)

        # Admin can delete shared asset
        self.client.force_authenticate(user=self.father)
        admin_del = self.client.delete(f'/api/families/assets/{self.shared_asset.id}/')
        self.assertEqual(admin_del.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Asset.objects.filter(id=self.shared_asset.id).exists())

    def test_ownership_conversions_and_no_ordinary_owner_transfer(self):
        # Non-admin cannot convert shared -> personal
        self.client.force_authenticate(user=self.daughter)
        non_admin_s2p = self.client.patch(
            f'/api/families/assets/{self.shared_asset.id}/',
            {'ownership_type': 'personal', 'owner': self.daughter.id},
            format='json',
        )
        self.assertEqual(non_admin_s2p.status_code, status.HTTP_403_FORBIDDEN)

        # Non-admin cannot convert personal -> shared
        non_admin_p2s = self.client.patch(
            f'/api/families/assets/{self.daughter_asset.id}/',
            {'ownership_type': 'shared', 'owner': None},
            format='json',
        )
        self.assertEqual(non_admin_p2s.status_code, status.HTTP_403_FORBIDDEN)

        # Non-admin owner cannot transfer personal ownership
        non_admin_transfer = self.client.patch(
            f'/api/families/assets/{self.daughter_asset.id}/',
            {'owner': self.son.id},
            format='json',
        )
        self.assertEqual(non_admin_transfer.status_code, status.HTTP_403_FORBIDDEN)

        # Admin who does NOT own personal asset cannot convert it to shared
        self.client.force_authenticate(user=self.father)
        admin_other_p2s = self.client.patch(
            f'/api/families/assets/{self.daughter_asset.id}/',
            {'ownership_type': 'shared', 'owner': None},
            format='json',
        )
        self.assertEqual(admin_other_p2s.status_code, status.HTTP_403_FORBIDDEN)

        # Admin who OWNS personal asset cannot change owner in ordinary editing
        admin_own_transfer = self.client.patch(
            f'/api/families/assets/{self.father_asset.id}/',
            {'owner': self.son.id},
            format='json',
        )
        self.assertEqual(admin_own_transfer.status_code, status.HTTP_403_FORBIDDEN)

        # Admin who OWNS personal asset CAN convert it to shared
        admin_own_p2s = self.client.patch(
            f'/api/families/assets/{self.father_asset.id}/',
            {'ownership_type': 'shared', 'owner': None},
            format='json',
        )
        self.assertEqual(admin_own_p2s.status_code, status.HTTP_200_OK)
        self.assertEqual(admin_own_p2s.data['ownership_type'], 'shared')
        self.assertIsNone(admin_own_p2s.data['owner'])

        # Admin can convert shared -> personal with valid same-family owner
        admin_s2p = self.client.patch(
            f'/api/families/assets/{self.shared_asset.id}/',
            {'ownership_type': 'personal', 'owner': self.son.id},
            format='json',
        )
        self.assertEqual(admin_s2p.status_code, status.HTTP_200_OK)
        self.assertEqual(admin_s2p.data['ownership_type'], 'personal')
        self.assertEqual(admin_s2p.data['owner'], self.son.id)

    def test_shared_asset_rejects_non_null_owner_input(self):
        # POST shared with non-null owner -> 400
        self.client.force_authenticate(user=self.father)
        post_invalid = self.client.post(
            '/api/families/assets/',
            {
                'name': 'Bad Shared Asset',
                'category': 'other',
                'ownership_type': 'shared',
                'owner': self.son.id,
            },
            format='json',
        )
        self.assertEqual(post_invalid.status_code, status.HTTP_400_BAD_REQUEST)

        # Admin PATCH remaining shared with non-null owner -> 400 (not silently dropped)
        patch_invalid = self.client.patch(
            f'/api/families/assets/{self.shared_asset.id}/',
            {'owner': self.son.id},
            format='json',
        )
        self.assertEqual(patch_invalid.status_code, status.HTTP_400_BAD_REQUEST)
        self.shared_asset.refresh_from_db()
        self.assertIsNone(self.shared_asset.owner)

        # Non-admin PATCH remaining shared with non-null owner -> 403
        self.client.force_authenticate(user=self.son)
        non_admin_assign = self.client.patch(
            f'/api/families/assets/{self.shared_asset.id}/',
            {'owner': self.son.id},
            format='json',
        )
        self.assertEqual(non_admin_assign.status_code, status.HTTP_403_FORBIDDEN)

    def test_cross_family_no_family_and_field_validations(self):
        # Cross-family detail blocked (404) & list isolated
        self.client.force_authenticate(user=self.outsider)
        outsider_list = self.client.get('/api/families/assets/')
        self.assertEqual(outsider_list.status_code, status.HTTP_200_OK)
        self.assertEqual(len(outsider_list.data), 1)
        self.assertEqual(outsider_list.data[0]['id'], self.family_b_asset.id)

        for method in ('get', 'patch', 'delete'):
            res = getattr(self.client, method)(
                f'/api/families/assets/{self.shared_asset.id}/',
                {'name': 'Hack'} if method == 'patch' else None,
                format='json',
            )
            self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

        # Cross-family owner and purchased_by rejected consistently (400) on POST & PATCH
        self.client.force_authenticate(user=self.father)
        post_cross_owner = self.client.post(
            '/api/families/assets/',
            {
                'name': 'Cross Owner',
                'category': 'other',
                'ownership_type': 'personal',
                'owner': self.outsider.id,
            },
            format='json',
        )
        self.assertEqual(post_cross_owner.status_code, status.HTTP_400_BAD_REQUEST)

        post_cross_purchaser = self.client.post(
            '/api/families/assets/',
            {
                'name': 'Cross Purchaser',
                'category': 'other',
                'ownership_type': 'shared',
                'purchased_by': self.outsider.id,
            },
            format='json',
        )
        self.assertEqual(post_cross_purchaser.status_code, status.HTTP_400_BAD_REQUEST)

        patch_cross_owner = self.client.patch(
            f'/api/families/assets/{self.shared_asset.id}/',
            {'ownership_type': 'personal', 'owner': self.outsider.id},
            format='json',
        )
        self.assertEqual(patch_cross_owner.status_code, status.HTTP_400_BAD_REQUEST)

        patch_cross_purchaser = self.client.patch(
            f'/api/families/assets/{self.shared_asset.id}/',
            {'purchased_by': self.outsider.id},
            format='json',
        )
        self.assertEqual(patch_cross_purchaser.status_code, status.HTTP_400_BAD_REQUEST)

        # No-family user cannot list, view, edit, delete, or create assets
        self.client.force_authenticate(user=self.nofamily_user)
        nofam_list = self.client.get('/api/families/assets/')
        self.assertEqual(nofam_list.status_code, status.HTTP_200_OK)
        self.assertEqual(len(nofam_list.data), 0)

        for method in ('get', 'patch', 'delete'):
            res = getattr(self.client, method)(
                f'/api/families/assets/{self.shared_asset.id}/',
                {'name': 'NoFam'} if method == 'patch' else None,
                format='json',
            )
            self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

        nofam_create = self.client.post(
            '/api/families/assets/',
            {'name': 'Orphan Asset', 'category': 'other', 'ownership_type': 'personal'},
            format='json',
        )
        self.assertEqual(nofam_create.status_code, status.HTTP_403_FORBIDDEN)

        # Purchase price, purchase date, and warranty expiry validation preserved
        self.client.force_authenticate(user=self.daughter)
        bad_price = self.client.post(
            '/api/families/assets/',
            {'name': 'Zero Price', 'category': 'other', 'purchase_price': '0.00'},
            format='json',
        )
        self.assertEqual(bad_price.status_code, status.HTTP_400_BAD_REQUEST)

        bad_purchase_date = self.client.post(
            '/api/families/assets/',
            {
                'name': 'Future Purchase',
                'category': 'other',
                'purchase_date': str(self.today + timedelta(days=5)),
            },
            format='json',
        )
        self.assertEqual(bad_purchase_date.status_code, status.HTTP_400_BAD_REQUEST)

        bad_warranty = self.client.post(
            '/api/families/assets/',
            {
                'name': 'Invalid Warranty',
                'category': 'other',
                'purchase_date': str(self.today),
                'warranty_expiry': str(self.today - timedelta(days=1)),
            },
            format='json',
        )
        self.assertEqual(bad_warranty.status_code, status.HTTP_400_BAD_REQUEST)



class NotificationPermissionTests(APITestCase):
    def setUp(self):
        self.today = timezone.localdate()

        self.family_a = Family.objects.create(name='Notif Family A')
        self.family_b = Family.objects.create(name='Notif Family B')

        self.father = User.objects.create_user(
            username='notif_father_a',
            password='Password123!',
            family=self.family_a,
            family_role='father',
            is_family_admin=True,
        )
        self.son = User.objects.create_user(
            username='notif_son_a',
            password='Password123!',
            family=self.family_a,
            family_role='son',
            is_family_admin=False,
        )
        self.daughter = User.objects.create_user(
            username='notif_daughter_a',
            password='Password123!',
            family=self.family_a,
            family_role='daughter',
            is_family_admin=False,
        )
        self.outsider = User.objects.create_user(
            username='notif_father_b',
            password='Password123!',
            family=self.family_b,
            family_role='father',
            is_family_admin=True,
        )
        self.nofamily_user = User.objects.create_user(
            username='notif_nofam',
            password='Password123!',
            family=None,
            family_role='son',
            is_family_admin=False,
        )

        self.son_asset = Asset.objects.create(
            family=self.family_a,
            ownership_type='personal',
            owner=self.son,
            purchased_by=self.son,
            name='Son Monitor',
            category='electronics',
        )
        self.daughter_asset = Asset.objects.create(
            family=self.family_a,
            ownership_type='personal',
            owner=self.daughter,
            purchased_by=self.daughter,
            name='Daughter Headphones',
            category='electronics',
        )
        self.son_task = Maintenance.objects.create(
            family=self.family_a,
            asset=self.son_asset,
            title='Calibrate Monitor',
            due_date=self.today + timedelta(days=2),
            status='pending',
            created_by=self.son,
        )
        self.daughter_task = Maintenance.objects.create(
            family=self.family_a,
            asset=self.daughter_asset,
            title='Replace Ear Cushions',
            due_date=self.today + timedelta(days=4),
            status='pending',
            created_by=self.daughter,
        )

        self.son_notif_old = Notification.objects.create(
            family=self.family_a,
            recipient=self.son,
            maintenance=self.son_task,
            title='Maintenance Reminder: Calibrate Monitor',
            message='Due soon',
            notification_type='maintenance',
            reminder_stage='7_days',
            is_read=False,
        )
        self.son_notif_new = Notification.objects.create(
            family=self.family_a,
            recipient=self.son,
            title='General Notice',
            message='Newer alert',
            notification_type='general',
            reminder_stage='',
            is_read=False,
        )
        self.daughter_notif = Notification.objects.create(
            family=self.family_a,
            recipient=self.daughter,
            maintenance=self.daughter_task,
            title='Maintenance Reminder: Replace Ear Cushions',
            message='Due in 4 days',
            notification_type='maintenance',
            reminder_stage='created',
            is_read=False,
        )
        self.father_notif = Notification.objects.create(
            family=self.family_a,
            recipient=self.father,
            title='Admin Notice',
            message='Admin only notification',
            notification_type='general',
            reminder_stage='',
            is_read=False,
        )

    def test_viewing_and_recipient_isolation_newest_first(self):
        # Son sees only his own notifications, ordered newest-first
        self.client.force_authenticate(user=self.son)
        list_res = self.client.get('/api/families/notifications/')
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(
            [item['id'] for item in list_res.data],
            [self.son_notif_new.id, self.son_notif_old.id],
        )

        # Son retrieves own notification with full representation
        own_detail = self.client.get(
            f'/api/families/notifications/{self.son_notif_old.id}/'
        )
        self.assertEqual(own_detail.status_code, status.HTTP_200_OK)
        for key in (
            'id',
            'family',
            'recipient',
            'maintenance',
            'title',
            'message',
            'notification_type',
            'reminder_stage',
            'is_read',
            'created_at',
        ):
            self.assertIn(key, own_detail.data)

        # Son cannot retrieve Daughter's notification
        other_detail = self.client.get(
            f'/api/families/notifications/{self.daughter_notif.id}/'
        )
        self.assertEqual(other_detail.status_code, status.HTTP_404_NOT_FOUND)

        # Admin sees only own notifications and cannot view member's personal notification
        self.client.force_authenticate(user=self.father)
        admin_list = self.client.get('/api/families/notifications/')
        self.assertEqual(admin_list.status_code, status.HTTP_200_OK)
        self.assertEqual([item['id'] for item in admin_list.data], [self.father_notif.id])

        admin_other_detail = self.client.get(
            f'/api/families/notifications/{self.daughter_notif.id}/'
        )
        self.assertEqual(admin_other_detail.status_code, status.HTTP_404_NOT_FOUND)

    def test_mark_read_unread_and_block_other_member_updates(self):
        self.client.force_authenticate(user=self.son)

        # Mark own notification as read -> returns full representation
        read_res = self.client.patch(
            f'/api/families/notifications/{self.son_notif_old.id}/',
            {'is_read': True},
            format='json',
        )
        self.assertEqual(read_res.status_code, status.HTTP_200_OK)
        self.assertTrue(read_res.data['is_read'])
        self.assertEqual(read_res.data['title'], self.son_notif_old.title)

        # Mark own notification as unread
        unread_res = self.client.patch(
            f'/api/families/notifications/{self.son_notif_old.id}/',
            {'is_read': False},
            format='json',
        )
        self.assertEqual(unread_res.status_code, status.HTTP_200_OK)
        self.assertFalse(unread_res.data['is_read'])

        # Invalid non-boolean is_read rejected
        bad_bool = self.client.patch(
            f'/api/families/notifications/{self.son_notif_old.id}/',
            {'is_read': 'not-a-bool'},
            format='json',
        )
        self.assertEqual(bad_bool.status_code, status.HTTP_400_BAD_REQUEST)

        # Cannot modify another member's notification (non-admin & admin)
        other_patch = self.client.patch(
            f'/api/families/notifications/{self.daughter_notif.id}/',
            {'is_read': True},
            format='json',
        )
        self.assertEqual(other_patch.status_code, status.HTTP_404_NOT_FOUND)

        self.client.force_authenticate(user=self.father)
        admin_patch_other = self.client.patch(
            f'/api/families/notifications/{self.daughter_notif.id}/',
            {'is_read': True},
            format='json',
        )
        self.assertEqual(admin_patch_other.status_code, status.HTTP_404_NOT_FOUND)
        self.daughter_notif.refresh_from_db()
        self.assertFalse(self.daughter_notif.is_read)

    def test_protected_fields_immutable_and_mixed_patch_atomic_rejection(self):
        self.client.force_authenticate(user=self.son)
        url = f'/api/families/notifications/{self.son_notif_old.id}/'

        protected_payloads = [
            {'title': 'Tampered Title'},
            {'message': 'Tampered Message'},
            {'notification_type': 'warranty'},
            {'reminder_stage': 'overdue'},
            {'maintenance': self.daughter_task.id},
            {'recipient': self.daughter.id},
            {'family': self.family_b.id},
            {'id': 99999},
            {'created_at': '2020-01-01T00:00:00Z'},
        ]

        for payload in protected_payloads:
            res = self.client.patch(url, payload, format='json')
            self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST, msg=str(payload))

        # Mixed payload containing valid is_read + protected field is rejected atomically
        mixed_res = self.client.patch(
            url,
            {'is_read': True, 'title': 'Mixed Attack'},
            format='json',
        )
        self.assertEqual(mixed_res.status_code, status.HTTP_400_BAD_REQUEST)

        self.son_notif_old.refresh_from_db()
        self.assertFalse(self.son_notif_old.is_read)
        self.assertEqual(self.son_notif_old.title, 'Maintenance Reminder: Calibrate Monitor')
        self.assertEqual(self.son_notif_old.message, 'Due soon')
        self.assertEqual(self.son_notif_old.notification_type, 'maintenance')
        self.assertEqual(self.son_notif_old.reminder_stage, '7_days')
        self.assertEqual(self.son_notif_old.maintenance_id, self.son_task.id)
        self.assertEqual(self.son_notif_old.recipient_id, self.son.id)
        self.assertEqual(self.son_notif_old.family_id, self.family_a.id)

    def test_post_and_delete_disabled_cross_family_and_no_family_blocked(self):
        # POST disabled (405) & DELETE disabled (405)
        self.client.force_authenticate(user=self.father)
        post_res = self.client.post(
            '/api/families/notifications/',
            {
                'title': 'Forged Alert',
                'message': 'Should fail',
                'notification_type': 'general',
            },
            format='json',
        )
        self.assertEqual(post_res.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

        del_res = self.client.delete(
            f'/api/families/notifications/{self.father_notif.id}/'
        )
        self.assertEqual(del_res.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertTrue(Notification.objects.filter(id=self.father_notif.id).exists())

        # Cross-family access blocked
        self.client.force_authenticate(user=self.outsider)
        outsider_list = self.client.get('/api/families/notifications/')
        self.assertEqual(outsider_list.status_code, status.HTTP_200_OK)
        self.assertEqual(len(outsider_list.data), 0)

        self.assertEqual(
            self.client.get(
                f'/api/families/notifications/{self.father_notif.id}/'
            ).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.patch(
                f'/api/families/notifications/{self.father_notif.id}/',
                {'is_read': True},
                format='json',
            ).status_code,
            status.HTTP_404_NOT_FOUND,
        )

        # No-family user receives empty list and 404 on detail
        self.client.force_authenticate(user=self.nofamily_user)
        nofam_list = self.client.get('/api/families/notifications/')
        self.assertEqual(nofam_list.status_code, status.HTTP_200_OK)
        self.assertEqual(len(nofam_list.data), 0)
        self.assertEqual(
            self.client.get(
                f'/api/families/notifications/{self.father_notif.id}/'
            ).status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_backend_generated_notifications_and_deduplication_preserved(self):
        # Immediate expiring-warranty notification on asset create
        self.client.force_authenticate(user=self.daughter)
        asset_res = self.client.post(
            '/api/families/assets/',
            {
                'name': 'Daughter Earbuds',
                'category': 'electronics',
                'ownership_type': 'personal',
                'warranty_expiry': str(self.today + timedelta(days=10)),
            },
            format='json',
        )
        self.assertEqual(asset_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            Notification.objects.filter(
                family=self.family_a,
                recipient=self.daughter,
                notification_type='warranty',
                title='Warranty Expiring Soon: Daughter Earbuds',
            ).count(),
            1,
        )

        # Immediate maintenance creation notification + reminder deduplication
        maint_res = self.client.post(
            '/api/families/maintenance/',
            {
                'asset': self.daughter_asset.id,
                'title': 'Check Firmware',
                'due_date': str(self.today + timedelta(days=3)),
            },
            format='json',
        )
        self.assertEqual(maint_res.status_code, status.HTTP_201_CREATED)
        created_task_id = maint_res.data['id']
        self.assertEqual(
            Notification.objects.filter(
                maintenance_id=created_task_id,
                recipient=self.daughter,
                reminder_stage='created',
            ).count(),
            1,
        )

        self.client.post('/api/families/maintenance-alerts/generate/')
        call_command('send_home_reminders', family_id=self.family_a.id)
        self.assertEqual(
            Notification.objects.filter(
                maintenance_id=created_task_id,
                recipient=self.daughter,
                reminder_stage='3_days',
            ).count(),
            1,
        )



class WarrantyNotificationTests(APITestCase):
    def setUp(self):
        self.today = timezone.localdate()

        self.family_a = Family.objects.create(name='Warranty Family A')
        self.family_b = Family.objects.create(name='Warranty Family B')

        self.father = User.objects.create_user(
            username='warr_father_a',
            password='Password123!',
            family=self.family_a,
            family_role='father',
            is_family_admin=True,
        )
        self.son = User.objects.create_user(
            username='warr_son_a',
            password='Password123!',
            family=self.family_a,
            family_role='son',
            is_family_admin=False,
        )
        self.daughter = User.objects.create_user(
            username='warr_daughter_a',
            password='Password123!',
            family=self.family_a,
            family_role='daughter',
            is_family_admin=False,
        )
        self.outsider = User.objects.create_user(
            username='warr_father_b',
            password='Password123!',
            family=self.family_b,
            family_role='father',
            is_family_admin=True,
        )

    def test_immediate_upcoming_and_expired_personal_and_shared(self):
        # Personal upcoming -> owner only
        self.client.force_authenticate(user=self.daughter)
        res_personal = self.client.post(
            '/api/families/assets/',
            {
                'name': 'Daughter Phone',
                'category': 'electronics',
                'ownership_type': 'personal',
                'warranty_expiry': str(self.today + timedelta(days=10)),
            },
            format='json',
        )
        self.assertEqual(res_personal.status_code, status.HTTP_201_CREATED)
        p_id = res_personal.data['id']

        p_notifs = Notification.objects.filter(asset_id=p_id, notification_type='warranty')
        self.assertEqual(p_notifs.count(), 1)
        self.assertEqual(p_notifs.first().recipient_id, self.daughter.id)
        self.assertEqual(p_notifs.first().reminder_stage, '30_days')
        self.assertIn('Warranty Expiring Soon: Daughter Phone', p_notifs.first().title)

        # Personal expired -> owner only with expired stage
        res_expired = self.client.post(
            '/api/families/assets/',
            {
                'name': 'Old Camera',
                'category': 'electronics',
                'ownership_type': 'personal',
                'warranty_expiry': str(self.today - timedelta(days=5)),
            },
            format='json',
        )
        self.assertEqual(res_expired.status_code, status.HTTP_201_CREATED)
        exp_notifs = Notification.objects.filter(
            asset_id=res_expired.data['id'], notification_type='warranty'
        )
        self.assertEqual(exp_notifs.count(), 1)
        self.assertEqual(exp_notifs.first().reminder_stage, 'expired')
        self.assertEqual(exp_notifs.first().recipient_id, self.daughter.id)

        # Shared upcoming -> all 3 family members, none outside family
        res_shared = self.client.post(
            '/api/families/assets/',
            {
                'name': 'Shared Washer',
                'category': 'appliances',
                'ownership_type': 'shared',
                'warranty_expiry': str(self.today + timedelta(days=15)),
            },
            format='json',
        )
        self.assertEqual(res_shared.status_code, status.HTTP_201_CREATED)
        s_notifs = Notification.objects.filter(
            asset_id=res_shared.data['id'], notification_type='warranty'
        )
        self.assertEqual(s_notifs.count(), 3)
        self.assertEqual(
            set(s_notifs.values_list('recipient_id', flat=True)),
            {self.father.id, self.son.id, self.daughter.id},
        )
        self.assertFalse(s_notifs.filter(recipient=self.outsider).exists())

    def test_api_command_and_combined_runs_idempotent_and_skip_expired(self):
        # Create asset beyond 30 days first, then move inside window via DB to test scheduled paths
        asset = Asset.objects.create(
            family=self.family_a,
            ownership_type='personal',
            owner=self.son,
            purchased_by=self.son,
            name='Son Gaming Laptop',
            category='electronics',
            warranty_expiry=self.today + timedelta(days=12),
        )
        expired_asset = Asset.objects.create(
            family=self.family_a,
            ownership_type='shared',
            owner=None,
            purchased_by=self.father,
            name='Expired Blender',
            category='appliances',
            warranty_expiry=self.today - timedelta(days=2),
        )

        # Scheduled API creates 30_days for Son, skips expired_asset
        self.client.force_authenticate(user=self.father)
        api_1 = self.client.post('/api/families/warranty-alerts/generate/')
        self.assertEqual(api_1.status_code, status.HTTP_200_OK)
        self.assertEqual(api_1.data['notifications_created'], 1)

        # Repeat API run -> 0 new
        api_2 = self.client.post('/api/families/warranty-alerts/generate/')
        self.assertEqual(api_2.status_code, status.HTTP_200_OK)
        self.assertEqual(api_2.data['notifications_created'], 0)

        # Repeated management command runs -> 0 new
        call_command('send_home_reminders', family_id=self.family_a.id)
        call_command('send_home_reminders', family_id=self.family_a.id)

        self.assertEqual(
            Notification.objects.filter(asset=asset, notification_type='warranty').count(),
            1,
        )
        self.assertEqual(
            Notification.objects.filter(
                asset=expired_asset, notification_type='warranty'
            ).count(),
            0,
        )

        # Immediate + API + command combined -> still 1 notification per recipient
        self.client.force_authenticate(user=self.daughter)
        imm_res = self.client.post(
            '/api/families/assets/',
            {
                'name': 'Daughter Desk Lamp',
                'category': 'other',
                'ownership_type': 'personal',
                'warranty_expiry': str(self.today + timedelta(days=20)),
            },
            format='json',
        )
        self.assertEqual(imm_res.status_code, status.HTTP_201_CREATED)
        self.client.post('/api/families/warranty-alerts/generate/')
        call_command('send_home_reminders', family_id=self.family_a.id)
        self.assertEqual(
            Notification.objects.filter(
                asset_id=imm_res.data['id'], notification_type='warranty'
            ).count(),
            1,
        )

    def test_two_same_named_assets_and_rename_sync(self):
        self.client.force_authenticate(user=self.father)
        res_1 = self.client.post(
            '/api/families/assets/',
            {
                'name': 'AC Unit',
                'category': 'appliances',
                'ownership_type': 'shared',
                'warranty_expiry': str(self.today + timedelta(days=10)),
            },
            format='json',
        )
        res_2 = self.client.post(
            '/api/families/assets/',
            {
                'name': 'AC Unit',
                'category': 'appliances',
                'ownership_type': 'shared',
                'warranty_expiry': str(self.today + timedelta(days=15)),
            },
            format='json',
        )
        self.assertEqual(res_1.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res_2.status_code, status.HTTP_201_CREATED)

        # Each asset notified all 3 family members independently
        self.assertEqual(
            Notification.objects.filter(
                asset_id=res_1.data['id'], notification_type='warranty'
            ).count(),
            3,
        )
        self.assertEqual(
            Notification.objects.filter(
                asset_id=res_2.data['id'], notification_type='warranty'
            ).count(),
            3,
        )

        # Mark one as read, then rename asset 1 -> updates existing notification without duplicate & preserves read state
        father_n = Notification.objects.get(
            asset_id=res_1.data['id'], recipient=self.father, notification_type='warranty'
        )
        father_n.is_read = True
        father_n.save(update_fields=['is_read'])

        rename_res = self.client.patch(
            f"/api/families/assets/{res_1.data['id']}/",
            {'name': 'Bedroom AC Unit'},
            format='json',
        )
        self.assertEqual(rename_res.status_code, status.HTTP_200_OK)
        self.assertEqual(
            Notification.objects.filter(
                asset_id=res_1.data['id'], notification_type='warranty'
            ).count(),
            3,
        )
        father_n.refresh_from_db()
        self.assertIn('Bedroom AC Unit', father_n.title)
        self.assertIn('Bedroom AC Unit', father_n.message)
        self.assertTrue(father_n.is_read)

        # Unrelated edit (brand) does not alter read state
        father_n.is_read = True
        father_n.save(update_fields=['is_read'])
        brand_res = self.client.patch(
            f"/api/families/assets/{res_1.data['id']}/",
            {'brand': 'Daikin'},
            format='json',
        )
        self.assertEqual(brand_res.status_code, status.HTTP_200_OK)
        father_n.refresh_from_db()
        self.assertTrue(father_n.is_read)

    def test_warranty_date_correction_extension_renewal_and_expiration(self):
        self.client.force_authenticate(user=self.son)
        d1 = self.today + timedelta(days=5)
        res = self.client.post(
            '/api/families/assets/',
            {
                'name': 'Son Printer',
                'category': 'electronics',
                'ownership_type': 'personal',
                'warranty_expiry': str(d1),
            },
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        asset_id = res.data['id']
        notif = Notification.objects.get(asset_id=asset_id, recipient=self.son)
        notif.is_read = True
        notif.save(update_fields=['is_read'])

        # Date correction within 30d -> updates message & marks unread
        d2 = self.today + timedelta(days=18)
        corr_res = self.client.patch(
            f'/api/families/assets/{asset_id}/',
            {'warranty_expiry': str(d2)},
            format='json',
        )
        self.assertEqual(corr_res.status_code, status.HTTP_200_OK)
        notif.refresh_from_db()
        self.assertIn(str(d2), notif.message)
        self.assertFalse(notif.is_read)
        self.assertEqual(
            Notification.objects.filter(asset_id=asset_id, notification_type='warranty').count(),
            1,
        )

        # Extension beyond 30d removes obsolete UNREAD notification
        far_future = self.today + timedelta(days=120)
        ext_res = self.client.patch(
            f'/api/families/assets/{asset_id}/',
            {'warranty_expiry': str(far_future)},
            format='json',
        )
        self.assertEqual(ext_res.status_code, status.HTTP_200_OK)
        self.assertEqual(
            Notification.objects.filter(
                asset_id=asset_id, notification_type='warranty', is_read=False
            ).count(),
            0,
        )

        # Test read history preservation on extension + renewal re-entering 30d window
        d3 = self.today + timedelta(days=10)
        self.client.patch(
            f'/api/families/assets/{asset_id}/',
            {'warranty_expiry': str(d3)},
            format='json',
        )
        notif = Notification.objects.get(asset_id=asset_id, recipient=self.son)
        notif.is_read = True
        notif.save(update_fields=['is_read'])

        # Extend beyond 30d while read -> preserved as historical read record
        self.client.patch(
            f'/api/families/assets/{asset_id}/',
            {'warranty_expiry': str(self.today + timedelta(days=90))},
            format='json',
        )
        self.assertTrue(
            Notification.objects.filter(asset_id=asset_id, is_read=True).exists()
        )

        # Simulate time passing so renewed expiry enters 30d window -> refreshes existing row to unread
        d_renewed = self.today + timedelta(days=14)
        Asset.objects.filter(id=asset_id).update(warranty_expiry=d_renewed)
        self.client.post('/api/families/warranty-alerts/generate/')
        notif.refresh_from_db()
        self.assertIn(str(d_renewed), notif.message)
        self.assertFalse(notif.is_read)
        self.assertEqual(
            Notification.objects.filter(asset_id=asset_id, reminder_stage='30_days').count(),
            1,
        )

        # Move to expired in past -> removes obsolete unread 30_days and creates expired alert
        past_date = self.today - timedelta(days=3)
        exp_res = self.client.patch(
            f'/api/families/assets/{asset_id}/',
            {'warranty_expiry': str(past_date)},
            format='json',
        )
        self.assertEqual(exp_res.status_code, status.HTTP_200_OK)
        self.assertFalse(
            Notification.objects.filter(
                asset_id=asset_id, reminder_stage='30_days', is_read=False
            ).exists()
        )
        exp_notif = Notification.objects.get(
            asset_id=asset_id, recipient=self.son, reminder_stage='expired'
        )
        self.assertIn(str(past_date), exp_notif.message)
        self.assertFalse(exp_notif.is_read)

    def test_personal_shared_conversions_reconcile_recipients(self):
        # Personal asset owned by admin -> convert to shared -> all members notified without duplicating admin
        self.client.force_authenticate(user=self.father)
        res = self.client.post(
            '/api/families/assets/',
            {
                'name': 'Home Router',
                'category': 'electronics',
                'ownership_type': 'personal',
                'warranty_expiry': str(self.today + timedelta(days=8)),
            },
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        asset_id = res.data['id']
        father_n = Notification.objects.get(asset_id=asset_id, recipient=self.father)
        father_n.is_read = True
        father_n.save(update_fields=['is_read'])

        p2s_res = self.client.patch(
            f'/api/families/assets/{asset_id}/',
            {'ownership_type': 'shared', 'owner': None},
            format='json',
        )
        self.assertEqual(p2s_res.status_code, status.HTTP_200_OK)
        self.assertEqual(
            Notification.objects.filter(asset_id=asset_id, notification_type='warranty').count(),
            3,
        )
        father_n.refresh_from_db()
        self.assertTrue(father_n.is_read)

        # Shared -> personal (Son becomes owner); mark Father's alert read, leave Daughter's unread
        # Daughter's obsolete unread alert is removed; Father's read history preserved; Son keeps his alert
        s2p_res = self.client.patch(
            f'/api/families/assets/{asset_id}/',
            {'ownership_type': 'personal', 'owner': self.son.id},
            format='json',
        )
        self.assertEqual(s2p_res.status_code, status.HTTP_200_OK)
        self.assertFalse(
            Notification.objects.filter(
                asset_id=asset_id, recipient=self.daughter, is_read=False
            ).exists()
        )
        self.assertTrue(
            Notification.objects.filter(
                asset_id=asset_id, recipient=self.father, is_read=True
            ).exists()
        )
        self.assertEqual(
            Notification.objects.filter(asset_id=asset_id, recipient=self.son).count(),
            1,
        )

    def test_asset_deletion_preserves_notifications_db_constraint_and_legacy_null(self):
        # Legacy NULL-asset notifications remain valid even with identical fields
        Notification.objects.create(
            family=self.family_a,
            recipient=self.father,
            asset=None,
            title='Legacy Warranty 1',
            message='Legacy',
            notification_type='warranty',
            reminder_stage='',
        )
        Notification.objects.create(
            family=self.family_a,
            recipient=self.father,
            asset=None,
            title='Legacy Warranty 2',
            message='Legacy',
            notification_type='warranty',
            reminder_stage='',
        )

        # Create asset with notification & check read-only asset field in API response
        self.client.force_authenticate(user=self.son)
        res = self.client.post(
            '/api/families/assets/',
            {
                'name': 'Son SSD',
                'category': 'electronics',
                'ownership_type': 'personal',
                'warranty_expiry': str(self.today + timedelta(days=9)),
            },
            format='json',
        )
        asset_id = res.data['id']
        list_res = self.client.get('/api/families/notifications/')
        self.assertEqual(list_res.data[0]['asset'], asset_id)

        # Clients cannot assign/change asset on notification PATCH (I2 protection preserved)
        notif_id = list_res.data[0]['id']
        patch_asset = self.client.patch(
            f'/api/families/notifications/{notif_id}/',
            {'asset': None},
            format='json',
        )
        self.assertEqual(patch_asset.status_code, status.HTTP_400_BAD_REQUEST)

        # Direct duplicate DB insertion rejected by unique_warranty_notification_per_asset_recipient_stage
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Notification.objects.create(
                    family=self.family_a,
                    recipient=self.son,
                    asset_id=asset_id,
                    title='Duplicate',
                    message='Duplicate',
                    notification_type='warranty',
                    reminder_stage='30_days',
                )

        # Deleting asset preserves notification with asset=NULL
        del_res = self.client.delete(f'/api/families/assets/{asset_id}/')
        self.assertEqual(del_res.status_code, status.HTTP_204_NO_CONTENT)
        preserved = Notification.objects.get(id=notif_id)
        self.assertIsNone(preserved.asset)
        self.assertIn('Son SSD', preserved.title)


class FamilyJoinRequestInputValidationTests(APITestCase):
    def setUp(self):
        self.family = Family.objects.create(name='Invite Family')
        self.admin = User.objects.create_user(
            username='invite_admin',
            password='Password123!',
            email='invite_admin@example.com',
            family=self.family,
            family_role='father',
            is_family_admin=True,
        )
        self.applicant = User.objects.create_user(
            username='invite_applicant',
            password='Password123!',
            email='invite_applicant@example.com',
            family=None,
            family_role='son',
            is_family_admin=False,
        )
        self.invitation = FamilyInvitation.objects.create(
            family=self.family,
            code='VALID_INVITE_CODE_123456',
            created_by=self.admin,
            expires_at=timezone.now() + timedelta(days=7),
            is_active=True,
        )

    def test_valid_string_code_and_whitespace_trimming_succeeds(self):
        self.client.force_authenticate(user=self.applicant)
        res = self.client.post(
            '/api/families/join-requests/',
            {'code': f'  {self.invitation.code}  '},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data['family'], self.family.id)
        self.assertEqual(res.data['status'], 'pending')

        # Existing duplicate pending request guard remains preserved
        dup_res = self.client.post(
            '/api/families/join-requests/',
            {'code': self.invitation.code, 'invitation_code': self.invitation.code},
            format='json',
        )
        self.assertEqual(dup_res.status_code, status.HTTP_400_BAD_REQUEST)

        # Admin approval workflow remains preserved
        self.client.force_authenticate(user=self.admin)
        approve_res = self.client.post(
            f"/api/families/join-requests/{res.data['id']}/approve/"
        )
        self.assertEqual(approve_res.status_code, status.HTTP_200_OK)
        self.applicant.refresh_from_db()
        self.assertEqual(self.applicant.family_id, self.family.id)

    def test_valid_invitation_code_fallback_trimming_succeeds(self):
        self.client.force_authenticate(user=self.applicant)
        res = self.client.post(
            '/api/families/join-requests/',
            {'invitation_code': f'\t{self.invitation.code}\n'},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data['invitation'], self.invitation.id)

    def test_rejects_missing_null_non_string_and_blank_inputs_with_400(self):
        self.client.force_authenticate(user=self.applicant)
        invalid_payloads = [
            {},
            ['not-a-dict'],
            123,
            'raw-string-payload',
            {'code': None},
            {'code': 12345},
            {'code': 12.34},
            {'code': True},
            {'code': ['code1']},
            {'code': {'nested': 'code'}},
            {'code': ''},
            {'code': '   \t\n  '},
            {'invitation_code': None},
            {'invitation_code': 12345},
            {'invitation_code': True},
            {'invitation_code': ['code1']},
            {'invitation_code': {'nested': 'code'}},
            {'invitation_code': ''},
            {'invitation_code': '   '},
        ]
        for payload in invalid_payloads:
            with self.subTest(payload=payload):
                res = self.client.post(
                    '/api/families/join-requests/',
                    payload,
                    format='json',
                )
                self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn('error', res.data)
        self.assertEqual(FamilyJoinRequest.objects.count(), 0)

    def test_preserves_existing_membership_expiry_and_inactive_rules(self):
        # Existing family member cannot submit join request
        self.client.force_authenticate(user=self.admin)
        member_res = self.client.post(
            '/api/families/join-requests/',
            {'code': self.invitation.code},
            format='json',
        )
        self.assertEqual(member_res.status_code, status.HTTP_403_FORBIDDEN)

        # Inactive & expired invitations return 400
        self.client.force_authenticate(user=self.applicant)
        inactive_inv = FamilyInvitation.objects.create(
            family=self.family,
            code='INACTIVE_CODE_123',
            created_by=self.admin,
            expires_at=timezone.now() + timedelta(days=7),
            is_active=False,
        )
        expired_inv = FamilyInvitation.objects.create(
            family=self.family,
            code='EXPIRED_CODE_123',
            created_by=self.admin,
            expires_at=timezone.now() - timedelta(minutes=1),
            is_active=True,
        )
        for bad_code in (inactive_inv.code, expired_inv.code, 'NONEXISTENT_CODE'):
            res = self.client.post(
                '/api/families/join-requests/',
                {'code': bad_code},
                format='json',
            )
            self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertEqual(res.data['error'], 'Invalid, expired, or inactive invitation code.')

