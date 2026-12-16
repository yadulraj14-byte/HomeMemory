from datetime import timedelta
from unittest.mock import patch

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


class FamilyInvitationWorkflowTests(APITestCase):
    def setUp(self):
        self.family_a = Family.objects.create(name='Family Alpha')
        self.family_b = Family.objects.create(name='Family Beta')

        self.admin_a = User.objects.create_user(
            username='admin_alpha',
            password='Password123!',
            email='admin_alpha@example.com',
            first_name='Alice',
            last_name='Alpha',
            family=self.family_a,
            family_role='mother',
            is_family_admin=True,
        )
        self.member_a = User.objects.create_user(
            username='member_alpha',
            password='Password123!',
            email='member_alpha@example.com',
            family=self.family_a,
            family_role='daughter',
            is_family_admin=False,
        )
        self.admin_b = User.objects.create_user(
            username='admin_beta',
            password='Password123!',
            email='admin_beta@example.com',
            family=self.family_b,
            family_role='father',
            is_family_admin=True,
        )
        self.nofam_user = User.objects.create_user(
            username='nofam_inviter',
            password='Password123!',
            email='nofam_inviter@example.com',
            family=None,
            family_role='son',
            is_family_admin=False,
        )

    def test_admin_creates_invitation_with_secure_code_and_7_day_expiry(self):
        self.client.force_authenticate(user=self.admin_a)
        before = timezone.now()
        res_1 = self.client.post('/api/families/invitations/', {}, format='json')
        res_2 = self.client.post('/api/families/invitations/', {}, format='json')
        after = timezone.now()

        self.assertEqual(res_1.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res_2.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res_1.data['family'], self.family_a.id)
        self.assertTrue(res_1.data['is_active'])
        self.assertGreaterEqual(len(res_1.data['code']), 24)
        self.assertNotEqual(res_1.data['code'], res_2.data['code'])

        inv = FamilyInvitation.objects.get(id=res_1.data['id'])
        self.assertEqual(inv.created_by_id, self.admin_a.id)
        self.assertGreaterEqual(inv.expires_at, before + timedelta(days=7) - timedelta(seconds=5))
        self.assertLessEqual(inv.expires_at, after + timedelta(days=7) + timedelta(seconds=5))

    def test_invitation_creation_permissions_non_admin_no_family_and_unauthenticated(self):
        # Unauthenticated blocked
        unauth_res = self.client.post('/api/families/invitations/', {}, format='json')
        self.assertEqual(unauth_res.status_code, status.HTTP_401_UNAUTHORIZED)

        # Non-admin member & user without family blocked
        for user in (self.member_a, self.nofam_user):
            self.client.force_authenticate(user=user)
            res = self.client.post('/api/families/invitations/', {}, format='json')
            self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

        self.assertEqual(FamilyInvitation.objects.count(), 0)

    def test_invitation_creation_ignores_protected_fields_rejects_non_dict_and_disallows_get(self):
        self.client.force_authenticate(user=self.admin_a)

        # GET listing is not exposed on create-only endpoint
        get_res = self.client.get('/api/families/invitations/')
        self.assertEqual(get_res.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

        # Non-object JSON payloads rejected cleanly without creating invitations
        for bad_payload in (['list'], 123, 'string-body'):
            bad_res = self.client.post('/api/families/invitations/', bad_payload, format='json')
            self.assertEqual(bad_res.status_code, status.HTTP_400_BAD_REQUEST)

        # Attempting to forge family, code, expiry, or inactive flag cannot target family_b
        spoof_res = self.client.post(
            '/api/families/invitations/',
            {
                'family': self.family_b.id,
                'code': 'SPOOFED_CODE',
                'is_active': False,
                'expires_at': '2030-01-01T00:00:00Z',
            },
            format='json',
        )
        self.assertEqual(spoof_res.status_code, status.HTTP_201_CREATED)
        inv = FamilyInvitation.objects.get(id=spoof_res.data['id'])
        self.assertEqual(inv.family_id, self.family_a.id)
        self.assertNotEqual(inv.code, 'SPOOFED_CODE')
        self.assertTrue(inv.is_active)

    def test_admin_deactivates_invitation_and_blocks_subsequent_join(self):
        inv = FamilyInvitation.objects.create(
            family=self.family_a,
            code='ACTIVE_TO_DEACTIVATE_123',
            created_by=self.admin_a,
            expires_at=timezone.now() + timedelta(days=7),
            is_active=True,
        )

        self.client.force_authenticate(user=self.admin_a)
        deact_res = self.client.post(f'/api/families/invitations/{inv.id}/deactivate/')
        self.assertEqual(deact_res.status_code, status.HTTP_200_OK)
        inv.refresh_from_db()
        self.assertFalse(inv.is_active)

        # Deactivated code cannot be used to submit a join request
        self.client.force_authenticate(user=self.nofam_user)
        join_res = self.client.post(
            '/api/families/join-requests/',
            {'code': inv.code},
            format='json',
        )
        self.assertEqual(join_res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(join_res.data['error'], 'Invalid, expired, or inactive invitation code.')
        self.assertEqual(FamilyJoinRequest.objects.count(), 0)

    def test_invitation_deactivation_permissions_cross_family_missing_and_repeated(self):
        inv_a = FamilyInvitation.objects.create(
            family=self.family_a,
            code='ALPHA_DEACTIVATE_TEST_123',
            created_by=self.admin_a,
            expires_at=timezone.now() + timedelta(days=7),
            is_active=True,
        )

        # Unauthenticated blocked
        unauth_res = self.client.post(f'/api/families/invitations/{inv_a.id}/deactivate/')
        self.assertEqual(unauth_res.status_code, status.HTTP_401_UNAUTHORIZED)

        # Non-admin member & user without family blocked (403)
        for user in (self.member_a, self.nofam_user):
            self.client.force_authenticate(user=user)
            res = self.client.post(f'/api/families/invitations/{inv_a.id}/deactivate/')
            self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

        # Cross-family admin cannot deactivate Family A invitation (404)
        self.client.force_authenticate(user=self.admin_b)
        cross_res = self.client.post(f'/api/families/invitations/{inv_a.id}/deactivate/')
        self.assertEqual(cross_res.status_code, status.HTTP_404_NOT_FOUND)
        inv_a.refresh_from_db()
        self.assertTrue(inv_a.is_active)

        # Nonexistent invitation ID returns 404
        self.client.force_authenticate(user=self.admin_a)
        missing_res = self.client.post('/api/families/invitations/999999/deactivate/')
        self.assertEqual(missing_res.status_code, status.HTTP_404_NOT_FOUND)

        # First deactivation succeeds; repeated deactivation returns 400
        ok_res = self.client.post(f'/api/families/invitations/{inv_a.id}/deactivate/')
        self.assertEqual(ok_res.status_code, status.HTTP_200_OK)
        repeat_res = self.client.post(f'/api/families/invitations/{inv_a.id}/deactivate/')
        self.assertEqual(repeat_res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(repeat_res.data['message'], 'Invitation is already inactive.')


class FamilyJoinRequestWorkflowAndSecurityTests(APITestCase):
    def setUp(self):
        self.family_a = Family.objects.create(name='Family Alpha')
        self.family_b = Family.objects.create(name='Family Beta')

        self.admin_a = User.objects.create_user(
            username='jr_admin_a',
            password='Password123!',
            email='jr_admin_a@example.com',
            family=self.family_a,
            family_role='father',
            is_family_admin=True,
        )
        self.member_a = User.objects.create_user(
            username='jr_member_a',
            password='Password123!',
            email='jr_member_a@example.com',
            family=self.family_a,
            family_role='mother',
            is_family_admin=False,
        )
        self.admin_b = User.objects.create_user(
            username='jr_admin_b',
            password='Password123!',
            email='jr_admin_b@example.com',
            family=self.family_b,
            family_role='father',
            is_family_admin=True,
        )
        self.applicant_1 = User.objects.create_user(
            username='jr_applicant_1',
            password='Password123!',
            email='jr_applicant_1@example.com',
            first_name='Riya',
            last_name='Sharma',
            family=None,
            family_role='daughter',
            is_family_admin=False,
        )
        self.applicant_2 = User.objects.create_user(
            username='jr_applicant_2',
            password='Password123!',
            email='jr_applicant_2@example.com',
            first_name='Arjun',
            last_name='Sharma',
            family=None,
            family_role='son',
            is_family_admin=False,
        )

        self.inv_a = FamilyInvitation.objects.create(
            family=self.family_a,
            code='FAMILY_A_CODE_987654',
            created_by=self.admin_a,
            expires_at=timezone.now() + timedelta(days=7),
            is_active=True,
        )
        self.inv_b = FamilyInvitation.objects.create(
            family=self.family_b,
            code='FAMILY_B_CODE_987654',
            created_by=self.admin_b,
            expires_at=timezone.now() + timedelta(days=7),
            is_active=True,
        )

    def _create_join_request(self, user, invitation):
        return FamilyJoinRequest.objects.create(
            family=invitation.family,
            user=user,
            invitation=invitation,
            status='pending',
        )

    def test_join_request_listing_admin_only_pending_only_and_family_isolated(self):
        req_a_pending = self._create_join_request(self.applicant_1, self.inv_a)
        FamilyJoinRequest.objects.create(
            family=self.family_a,
            user=self.applicant_2,
            invitation=self.inv_a,
            status='rejected',
            reviewed_by=self.admin_a,
            reviewed_at=timezone.now(),
        )
        req_b_pending = self._create_join_request(self.applicant_2, self.inv_b)

        # Unauthenticated blocked
        unauth = self.client.get('/api/families/join-requests/pending/')
        self.assertEqual(unauth.status_code, status.HTTP_401_UNAUTHORIZED)

        # Non-admin family member and user without a family receive 403
        for denied_user in (self.member_a, self.applicant_1):
            self.client.force_authenticate(user=denied_user)
            denied_res = self.client.get('/api/families/join-requests/pending/')
            self.assertEqual(denied_res.status_code, status.HTTP_403_FORBIDDEN)

        # Family A admin sees only pending requests for Family A
        self.client.force_authenticate(user=self.admin_a)
        res_a = self.client.get('/api/families/join-requests/pending/')
        self.assertEqual(res_a.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_a.data), 1)
        self.assertEqual(res_a.data[0]['id'], req_a_pending.id)
        self.assertEqual(res_a.data[0]['username'], self.applicant_1.username)
        self.assertEqual(res_a.data[0]['family_role'], 'daughter')

        # Family B admin sees only pending requests for Family B
        self.client.force_authenticate(user=self.admin_b)
        res_b = self.client.get('/api/families/join-requests/pending/')
        self.assertEqual(res_b.status_code, status.HTTP_200_OK)
        self.assertEqual([item['id'] for item in res_b.data], [req_b_pending.id])

    def test_approve_join_request_assigns_family_preserves_role_and_sets_audit_fields(self):
        # Simulate user with stale flag reset cleanly during approval
        self.applicant_1.is_family_admin = True
        self.applicant_1.save(update_fields=['is_family_admin'])
        req_a = self._create_join_request(self.applicant_1, self.inv_a)

        self.client.force_authenticate(user=self.admin_a)
        res = self.client.post(f'/api/families/join-requests/{req_a.id}/approve/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        self.applicant_1.refresh_from_db()
        req_a.refresh_from_db()
        self.assertEqual(self.applicant_1.family_id, self.family_a.id)
        self.assertEqual(self.applicant_1.family_role, 'daughter')
        self.assertFalse(self.applicant_1.is_family_admin)
        self.assertEqual(req_a.status, 'approved')
        self.assertEqual(req_a.reviewed_by_id, self.admin_a.id)
        self.assertIsNotNone(req_a.reviewed_at)

    def test_approve_join_request_permissions_cross_family_missing_and_repeat(self):
        req_a = self._create_join_request(self.applicant_1, self.inv_a)

        # Unauthenticated -> 401
        self.assertEqual(
            self.client.post(f'/api/families/join-requests/{req_a.id}/approve/').status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        # Non-admin member & no-family applicant -> 403
        for user in (self.member_a, self.applicant_1):
            self.client.force_authenticate(user=user)
            self.assertEqual(
                self.client.post(f'/api/families/join-requests/{req_a.id}/approve/').status_code,
                status.HTTP_403_FORBIDDEN,
            )

        # Cross-family admin -> 404 (cannot approve Family A request)
        self.client.force_authenticate(user=self.admin_b)
        self.assertEqual(
            self.client.post(f'/api/families/join-requests/{req_a.id}/approve/').status_code,
            status.HTTP_404_NOT_FOUND,
        )

        # Nonexistent request -> 404
        self.client.force_authenticate(user=self.admin_a)
        self.assertEqual(
            self.client.post('/api/families/join-requests/999999/approve/').status_code,
            status.HTTP_404_NOT_FOUND,
        )

        # State remained untouched before valid approval
        self.applicant_1.refresh_from_db()
        req_a.refresh_from_db()
        self.assertIsNone(self.applicant_1.family)
        self.assertEqual(req_a.status, 'pending')

        # Valid approve -> 200; repeating approve -> 404
        self.assertEqual(
            self.client.post(f'/api/families/join-requests/{req_a.id}/approve/').status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            self.client.post(f'/api/families/join-requests/{req_a.id}/approve/').status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_approve_fails_safely_when_user_already_joined_another_family(self):
        req_a = self._create_join_request(self.applicant_1, self.inv_a)
        req_b = self._create_join_request(self.applicant_1, self.inv_b)

        # Family B approves first
        self.client.force_authenticate(user=self.admin_b)
        res_b = self.client.post(f'/api/families/join-requests/{req_b.id}/approve/')
        self.assertEqual(res_b.status_code, status.HTTP_200_OK)

        # Family A attempts to approve second -> 400 and Family B membership stays intact
        self.client.force_authenticate(user=self.admin_a)
        res_a = self.client.post(f'/api/families/join-requests/{req_a.id}/approve/')
        self.assertEqual(res_a.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(res_a.data['error'], 'This user already belongs to a family.')

        self.applicant_1.refresh_from_db()
        req_a.refresh_from_db()
        self.assertEqual(self.applicant_1.family_id, self.family_b.id)
        self.assertEqual(req_a.status, 'pending')

    def test_reject_join_request_keeps_no_family_and_blocks_reapprove(self):
        req_a = self._create_join_request(self.applicant_1, self.inv_a)

        self.client.force_authenticate(user=self.admin_a)
        res = self.client.post(f'/api/families/join-requests/{req_a.id}/reject/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        self.applicant_1.refresh_from_db()
        req_a.refresh_from_db()
        self.assertIsNone(self.applicant_1.family)
        self.assertFalse(self.applicant_1.is_family_admin)
        self.assertEqual(req_a.status, 'rejected')
        self.assertEqual(req_a.reviewed_by_id, self.admin_a.id)
        self.assertIsNotNone(req_a.reviewed_at)

        # Rejected request cannot later be approved (returns 404)
        reapprove = self.client.post(f'/api/families/join-requests/{req_a.id}/approve/')
        self.assertEqual(reapprove.status_code, status.HTTP_404_NOT_FOUND)
        self.applicant_1.refresh_from_db()
        self.assertIsNone(self.applicant_1.family)

    def test_reject_join_request_permissions_cross_family_missing_and_conflicts(self):
        req_a = self._create_join_request(self.applicant_1, self.inv_a)

        # Unauthenticated -> 401
        self.assertEqual(
            self.client.post(f'/api/families/join-requests/{req_a.id}/reject/').status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        # Non-admin member & applicant -> 403
        for user in (self.member_a, self.applicant_1):
            self.client.force_authenticate(user=user)
            self.assertEqual(
                self.client.post(f'/api/families/join-requests/{req_a.id}/reject/').status_code,
                status.HTTP_403_FORBIDDEN,
            )

        # Cross-family admin & nonexistent request -> 404
        self.client.force_authenticate(user=self.admin_b)
        self.assertEqual(
            self.client.post(f'/api/families/join-requests/{req_a.id}/reject/').status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.client.force_authenticate(user=self.admin_a)
        self.assertEqual(
            self.client.post('/api/families/join-requests/999999/reject/').status_code,
            status.HTTP_404_NOT_FOUND,
        )

        # Still pending after denied attempts
        req_a.refresh_from_db()
        self.assertEqual(req_a.status, 'pending')

        # Reject once -> 200; repeat reject -> 404
        self.assertEqual(
            self.client.post(f'/api/families/join-requests/{req_a.id}/reject/').status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            self.client.post(f'/api/families/join-requests/{req_a.id}/reject/').status_code,
            status.HTTP_404_NOT_FOUND,
        )

        # Already-approved request cannot be rejected without modifying membership
        req_2 = self._create_join_request(self.applicant_2, self.inv_a)
        self.assertEqual(
            self.client.post(f'/api/families/join-requests/{req_2.id}/approve/').status_code,
            status.HTTP_200_OK,
        )
        conflict_reject = self.client.post(f'/api/families/join-requests/{req_2.id}/reject/')
        self.assertEqual(conflict_reject.status_code, status.HTTP_404_NOT_FOUND)
        self.applicant_2.refresh_from_db()
        self.assertEqual(self.applicant_2.family_id, self.family_a.id)

    def test_rejected_user_can_reapply_with_active_invitation(self):
        req_1 = self._create_join_request(self.applicant_1, self.inv_a)
        self.client.force_authenticate(user=self.admin_a)
        self.assertEqual(
            self.client.post(f'/api/families/join-requests/{req_1.id}/reject/').status_code,
            status.HTTP_200_OK,
        )

        # Only pending requests are constrained by unique_pending_family_join_request
        self.client.force_authenticate(user=self.applicant_1)
        reapply = self.client.post(
            '/api/families/join-requests/',
            {'code': self.inv_a.code},
            format='json',
        )
        self.assertEqual(reapply.status_code, status.HTTP_201_CREATED)
        self.assertEqual(FamilyJoinRequest.objects.filter(user=self.applicant_1, family=self.family_a).count(), 2)

    def test_failed_operations_leave_database_state_unmodified(self):
        req_a = self._create_join_request(self.applicant_1, self.inv_a)

        # Series of unauthorized / cross-family requests
        self.client.force_authenticate(user=self.member_a)
        self.client.post('/api/families/invitations/', {}, format='json')
        self.client.post(f'/api/families/invitations/{self.inv_a.id}/deactivate/')
        self.client.get('/api/families/join-requests/pending/')
        self.client.post(f'/api/families/join-requests/{req_a.id}/approve/')
        self.client.post(f'/api/families/join-requests/{req_a.id}/reject/')

        self.client.force_authenticate(user=self.admin_b)
        self.client.post(f'/api/families/invitations/{self.inv_a.id}/deactivate/')
        self.client.post(f'/api/families/join-requests/{req_a.id}/approve/')
        self.client.post(f'/api/families/join-requests/{req_a.id}/reject/')

        # Confirm zero partial mutations in DB
        self.inv_a.refresh_from_db()
        req_a.refresh_from_db()
        self.applicant_1.refresh_from_db()
        self.assertTrue(self.inv_a.is_active)
        self.assertEqual(req_a.status, 'pending')
        self.assertIsNone(req_a.reviewed_by)
        self.assertIsNone(req_a.reviewed_at)
        self.assertIsNone(self.applicant_1.family)
        self.assertEqual(FamilyInvitation.objects.count(), 2)
        self.assertEqual(FamilyJoinRequest.objects.count(), 1)

    def test_concurrent_duplicate_join_request_integrity_error_returns_400(self):
        # Pre-existing pending request triggers the DB unique_pending_family_join_request constraint
        # if the pre-check race condition misses it.
        existing = self._create_join_request(self.applicant_1, self.inv_a)
        self.client.force_authenticate(user=self.applicant_1)

        with patch('family.views.FamilyJoinRequest.objects.filter') as mock_filter:
            mock_filter.return_value.exists.return_value = False
            res = self.client.post(
                '/api/families/join-requests/',
                {'code': self.inv_a.code},
                format='json',
            )

        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            res.data,
            {'message': 'You already have a pending request for this family.'},
        )
        # Outer transaction and DB rows remain intact and uncorrupted
        self.assertEqual(FamilyJoinRequest.objects.filter(user=self.applicant_1, family=self.family_a).count(), 1)
        self.assertEqual(FamilyJoinRequest.objects.get(id=existing.id).status, 'pending')

    def test_sequential_duplicate_join_request_preserves_consistent_400_response(self):
        self.client.force_authenticate(user=self.applicant_1)
        first = self.client.post(
            '/api/families/join-requests/',
            {'code': self.inv_a.code},
            format='json',
        )
        second = self.client.post(
            '/api/families/join-requests/',
            {'code': self.inv_a.code},
            format='json',
        )
        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        self.assertEqual(second.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            second.data,
            {'message': 'You already have a pending request for this family.'},
        )
        self.assertEqual(FamilyJoinRequest.objects.filter(user=self.applicant_1, family=self.family_a).count(), 1)

    def test_pending_listing_excludes_users_already_in_another_family_without_mutating_stale_rows(self):
        # applicant_1 submits requests to both Family A and Family B; applicant_2 submits only to Family A
        req_a_stale = self._create_join_request(self.applicant_1, self.inv_a)
        req_b = self._create_join_request(self.applicant_1, self.inv_b)
        req_a_actionable = self._create_join_request(self.applicant_2, self.inv_a)

        # Separate pending request in Family B from a third user to verify cross-family isolation
        applicant_3 = User.objects.create_user(
            username='jr_applicant_3',
            password='Password123!',
            email='jr_applicant_3@example.com',
            family=None,
            family_role='daughter',
            is_family_admin=False,
        )
        req_b_other = self._create_join_request(applicant_3, self.inv_b)

        # Family B approves applicant_1
        self.client.force_authenticate(user=self.admin_b)
        approve_b = self.client.post(f'/api/families/join-requests/{req_b.id}/approve/')
        self.assertEqual(approve_b.status_code, status.HTTP_200_OK)

        # Family A admin sees only applicant_2's actionable request (stale request & Family B's req excluded)
        self.client.force_authenticate(user=self.admin_a)
        list_a = self.client.get('/api/families/join-requests/pending/')
        self.assertEqual(list_a.status_code, status.HTTP_200_OK)
        self.assertEqual([item['id'] for item in list_a.data], [req_a_actionable.id])

        # Family B admin still sees only applicant_3's pending request
        self.client.force_authenticate(user=self.admin_b)
        list_b = self.client.get('/api/families/join-requests/pending/')
        self.assertEqual(list_b.status_code, status.HTTP_200_OK)
        self.assertEqual([item['id'] for item in list_b.data], [req_b_other.id])

        # Stale DB record in Family A was preserved untouched (not deleted/rejected/mutated)
        req_a_stale.refresh_from_db()
        self.assertEqual(req_a_stale.status, 'pending')
        self.assertIsNone(req_a_stale.reviewed_by)
        self.assertIsNone(req_a_stale.reviewed_at)

        # Remaining actionable request in Family A approves cleanly
        self.client.force_authenticate(user=self.admin_a)
        approve_a = self.client.post(f'/api/families/join-requests/{req_a_actionable.id}/approve/')
        self.assertEqual(approve_a.status_code, status.HTTP_200_OK)
        self.applicant_2.refresh_from_db()
        self.assertEqual(self.applicant_2.family_id, self.family_a.id)

    def test_pending_listing_excludes_user_who_created_their_own_family(self):
        stale_req = self._create_join_request(self.applicant_1, self.inv_a)
        self.client.force_authenticate(user=self.applicant_1)
        create_res = self.client.post('/api/families/', {'name': 'Self Created Family'}, format='json')
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)

        self.client.force_authenticate(user=self.admin_a)
        list_res = self.client.get('/api/families/join-requests/pending/')
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(list_res.data, [])
        stale_req.refresh_from_db()
        self.assertEqual(stale_req.status, 'pending')


class MaintenanceNotificationReliabilityTests(APITestCase):
    def setUp(self):
        self.today = timezone.localdate()

        self.family_a = Family.objects.create(name='Reliable Family A')
        self.family_b = Family.objects.create(name='Reliable Family B')

        self.admin_a = User.objects.create_user(
            username='rel_admin_a',
            password='Password123!',
            email='rel_admin_a@example.com',
            family=self.family_a,
            family_role='father',
            is_family_admin=True,
        )
        self.son_a = User.objects.create_user(
            username='rel_son_a',
            password='Password123!',
            email='rel_son_a@example.com',
            family=self.family_a,
            family_role='son',
            is_family_admin=False,
        )
        self.admin_b = User.objects.create_user(
            username='rel_admin_b',
            password='Password123!',
            email='rel_admin_b@example.com',
            family=self.family_b,
            family_role='mother',
            is_family_admin=True,
        )
        self.nofam_user = User.objects.create_user(
            username='rel_nofam',
            password='Password123!',
            email='rel_nofam@example.com',
            family=None,
            family_role='daughter',
            is_family_admin=False,
        )

        self.personal_asset_a = Asset.objects.create(
            family=self.family_a,
            ownership_type='personal',
            owner=self.son_a,
            purchased_by=self.son_a,
            name='Son Gaming PC',
            category='electronics',
        )
        self.shared_asset_a = Asset.objects.create(
            family=self.family_a,
            ownership_type='shared',
            owner=None,
            purchased_by=self.admin_a,
            name='Shared Water Heater',
            category='appliances',
        )
        self.shared_asset_b = Asset.objects.create(
            family=self.family_b,
            ownership_type='shared',
            owner=None,
            purchased_by=self.admin_b,
            name='Family B Boiler',
            category='appliances',
        )

    def test_all_reminder_stages_personal_shared_and_completed_skip(self):
        stage_offsets = [
            (30, '30_days', 'pending'),
            (7, '7_days', 'in_progress'),
            (3, '3_days', 'pending'),
            (1, '1_day', 'pending'),
            (0, 'due_today', 'in_progress'),
            (-2, 'overdue', 'pending'),
        ]
        created_tasks = {}
        for offset, stage, task_status in stage_offsets:
            created_tasks[stage] = Maintenance.objects.create(
                family=self.family_a,
                asset=self.personal_asset_a,
                title=f'Personal {stage}',
                due_date=self.today + timedelta(days=offset),
                status=task_status,
                created_by=self.son_a,
            )

        # Out-of-window and completed tasks must be skipped
        out_of_window = Maintenance.objects.create(
            family=self.family_a,
            asset=self.personal_asset_a,
            title='Future 15 Days',
            due_date=self.today + timedelta(days=15),
            status='pending',
            created_by=self.son_a,
        )
        completed_task = Maintenance.objects.create(
            family=self.family_a,
            asset=self.shared_asset_a,
            title='Already Done',
            due_date=self.today,
            status='completed',
            created_by=self.admin_a,
        )
        # Shared active task should notify all members of Family A only
        shared_task = Maintenance.objects.create(
            family=self.family_a,
            asset=self.shared_asset_a,
            title='Flush Tank',
            due_date=self.today + timedelta(days=1),
            status='pending',
            created_by=self.admin_a,
        )
        # Cross-family task stays isolated from Family A API call
        family_b_task = Maintenance.objects.create(
            family=self.family_b,
            asset=self.shared_asset_b,
            title='Beta Check',
            due_date=self.today,
            status='pending',
            created_by=self.admin_b,
        )

        # Preserve N-4: non-admin family member can trigger generation for their family
        self.client.force_authenticate(user=self.son_a)
        res = self.client.post('/api/families/maintenance-alerts/generate/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['tasks_checked'], 8)
        self.assertEqual(res.data['notifications_created'], 8)

        for _, stage, _ in stage_offsets:
            task = created_tasks[stage]
            qs = Notification.objects.filter(maintenance=task, reminder_stage=stage)
            self.assertEqual(qs.count(), 1)
            self.assertEqual(qs.first().recipient_id, self.son_a.id)

        shared_recipients = set(
            Notification.objects.filter(
                maintenance=shared_task, reminder_stage='1_day'
            ).values_list('recipient_id', flat=True)
        )
        self.assertEqual(shared_recipients, {self.admin_a.id, self.son_a.id})
        self.assertEqual(Notification.objects.filter(maintenance=out_of_window).count(), 0)
        self.assertEqual(Notification.objects.filter(maintenance=completed_task).count(), 0)
        self.assertEqual(Notification.objects.filter(maintenance=family_b_task).count(), 0)

        # Sequential repeat returns 0 new notifications and creates no duplicates
        repeat_res = self.client.post('/api/families/maintenance-alerts/generate/')
        self.assertEqual(repeat_res.status_code, status.HTTP_200_OK)
        self.assertEqual(repeat_res.data['notifications_created'], 0)
        self.assertEqual(Notification.objects.filter(family=self.family_a).count(), 8)

        # Preserved no-family response (N-4)
        self.client.force_authenticate(user=self.nofam_user)
        nofam_res = self.client.post('/api/families/maintenance-alerts/generate/')
        self.assertEqual(nofam_res.status_code, status.HTTP_200_OK)
        self.assertEqual(nofam_res.data['message'], 'You are not connected to a family yet.')

    def test_concurrent_duplicate_in_api_generation_recovers_and_counts_accurately(self):
        conflicting_task = Maintenance.objects.create(
            family=self.family_a,
            asset=self.personal_asset_a,
            title='Clean Fans',
            due_date=self.today + timedelta(days=1),
            status='pending',
            created_by=self.son_a,
        )
        fresh_task = Maintenance.objects.create(
            family=self.family_a,
            asset=self.shared_asset_a,
            title='Check Valve',
            due_date=self.today,
            status='pending',
            created_by=self.admin_a,
        )
        Notification.objects.create(
            family=self.family_a,
            recipient=self.son_a,
            maintenance=conflicting_task,
            title='Existing',
            message='Existing',
            notification_type='maintenance',
            reminder_stage='1_day',
        )

        orig_get_or_create = Notification.objects.get_or_create

        def simulated_race_get_or_create(*args, **kwargs):
            if (
                kwargs.get('maintenance') == conflicting_task
                and kwargs.get('recipient') == self.son_a
                and kwargs.get('reminder_stage') == '1_day'
            ):
                # Force direct INSERT to hit DB unique_maintenance_reminder_per_recipient_stage
                defaults = kwargs.get('defaults', {})
                return Notification.objects.create(
                    maintenance=kwargs['maintenance'],
                    recipient=kwargs['recipient'],
                    reminder_stage=kwargs['reminder_stage'],
                    **defaults,
                ), True
            return orig_get_or_create(*args, **kwargs)

        self.client.force_authenticate(user=self.admin_a)
        with patch(
            'family.notification_services.Notification.objects.get_or_create',
            side_effect=simulated_race_get_or_create,
        ):
            res = self.client.post('/api/families/maintenance-alerts/generate/')

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['tasks_checked'], 2)
        # Existing conflicted row is NOT counted; the 2 fresh shared recipients ARE created & counted
        self.assertEqual(res.data['notifications_created'], 2)
        self.assertEqual(
            Notification.objects.filter(maintenance=conflicting_task, reminder_stage='1_day').count(),
            1,
        )
        self.assertEqual(
            Notification.objects.filter(maintenance=fresh_task, reminder_stage='due_today').count(),
            2,
        )

    def test_concurrent_duplicate_in_management_command_recovers_safely(self):
        conflicting_task = Maintenance.objects.create(
            family=self.family_a,
            asset=self.personal_asset_a,
            title='CMD Conflict Task',
            due_date=self.today - timedelta(days=1),
            status='pending',
            created_by=self.son_a,
        )
        fresh_task = Maintenance.objects.create(
            family=self.family_a,
            asset=self.personal_asset_a,
            title='CMD Fresh Task',
            due_date=self.today + timedelta(days=7),
            status='in_progress',
            created_by=self.son_a,
        )
        Notification.objects.create(
            family=self.family_a,
            recipient=self.son_a,
            maintenance=conflicting_task,
            title='Existing Overdue',
            message='Existing Overdue',
            notification_type='maintenance',
            reminder_stage='overdue',
        )

        orig_get_or_create = Notification.objects.get_or_create

        def simulated_race_get_or_create(*args, **kwargs):
            if (
                kwargs.get('maintenance') == conflicting_task
                and kwargs.get('recipient') == self.son_a
                and kwargs.get('reminder_stage') == 'overdue'
            ):
                defaults = kwargs.get('defaults', {})
                return Notification.objects.create(
                    maintenance=kwargs['maintenance'],
                    recipient=kwargs['recipient'],
                    reminder_stage=kwargs['reminder_stage'],
                    **defaults,
                ), True
            return orig_get_or_create(*args, **kwargs)

        with patch(
            'family.notification_services.Notification.objects.get_or_create',
            side_effect=simulated_race_get_or_create,
        ):
            call_command('send_home_reminders', family_id=self.family_a.id)

        self.assertEqual(
            Notification.objects.filter(maintenance=conflicting_task, reminder_stage='overdue').count(),
            1,
        )
        self.assertEqual(
            Notification.objects.filter(maintenance=fresh_task, reminder_stage='7_days').count(),
            1,
        )
        self.assertEqual(Notification.objects.filter(family=self.family_a).count(), 2)

    def test_initial_maintenance_notification_handles_integrity_error_and_re_raises_unrelated_errors(self):
        from .notification_services import create_maintenance_notification_safely

        self.client.force_authenticate(user=self.admin_a)
        res = self.client.post(
            '/api/families/maintenance/',
            {
                'asset': self.shared_asset_a.id,
                'title': 'Annual HVAC Tuneup',
                'due_date': str(self.today + timedelta(days=5)),
            },
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        task = Maintenance.objects.get(id=res.data['id'])
        self.assertEqual(
            Notification.objects.filter(maintenance=task, reminder_stage='created').count(),
            2,
        )

        # Simulate concurrent created-stage collision recovering cleanly without creating duplicates
        with patch(
            'family.notification_services.Notification.objects.get_or_create',
            side_effect=lambda *a, **kw: (
                Notification.objects.create(
                    maintenance=kw['maintenance'],
                    recipient=kw['recipient'],
                    reminder_stage=kw['reminder_stage'],
                    **kw['defaults'],
                ),
                True,
            ),
        ):
            notif, created = create_maintenance_notification_safely(
                maintenance=task,
                recipient=self.admin_a,
                reminder_stage='created',
                family=self.family_a,
                title='Duplicate',
                message='Duplicate',
            )
        self.assertFalse(created)
        self.assertEqual(notif.recipient_id, self.admin_a.id)

        # Unrelated IntegrityError (NOT NULL constraint when no matching row exists) is NOT suppressed
        with self.assertRaises(IntegrityError):
            create_maintenance_notification_safely(
                maintenance=task,
                recipient=self.admin_a,
                reminder_stage='nonexistent_stage',
                family=self.family_a,
                title=None,
                message='Should fail immediately on NOT NULL constraint',
            )
        # Transaction remains healthy after atomic savepoint rollback
        self.assertEqual(
            Notification.objects.filter(maintenance=task, reminder_stage='created').count(),
            2,
        )

    def test_cross_family_personal_owner_excluded_and_shared_queries_do_not_scale_with_tasks(self):
        # Cross-family owner must never receive notifications for Family A task
        cross_family_personal = Asset.objects.create(
            family=self.family_a,
            ownership_type='personal',
            owner=self.admin_b,
            purchased_by=self.admin_a,
            name='Mismatched Owner Asset',
            category='other',
        )
        cross_task = Maintenance.objects.create(
            family=self.family_a,
            asset=cross_family_personal,
            title='Cross Task',
            due_date=self.today + timedelta(days=1),
            status='pending',
            created_by=self.admin_a,
        )

        # Multiple shared-asset tasks should reuse cached family members instead of querying User per task
        for idx in range(5):
            Maintenance.objects.create(
                family=self.family_a,
                asset=self.shared_asset_a,
                title=f'Shared Batch {idx}',
                due_date=self.today + timedelta(days=1),
                status='pending',
                created_by=self.admin_a,
            )

        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        self.client.force_authenticate(user=self.admin_a)
        with CaptureQueriesContext(connection) as ctx:
            res = self.client.post('/api/families/maintenance-alerts/generate/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['tasks_checked'], 6)
        self.assertEqual(res.data['notifications_created'], 10)
        self.assertEqual(Notification.objects.filter(maintenance=cross_task).count(), 0)
        user_selects = [
            q['sql']
            for q in ctx
            if 'FROM "users_user"' in q['sql'] and q['sql'].lstrip().startswith('SELECT')
        ]
        # Cached once for the family across all 5 shared-asset tasks
        self.assertEqual(len(user_selects), 1)

