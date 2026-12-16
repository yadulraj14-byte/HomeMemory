
from django.utils import timezone
from django.db import IntegrityError, transaction
import secrets
from datetime import timedelta
from users.models import User
from django.db.models import Sum
from rest_framework.response import Response
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied,ValidationError

from .models import Family, Asset,Maintenance,Expense,Notification, FamilyInvitation,FamilyJoinRequest
from .serializers import (
    FamilySerializer,
    FamilyMemberSerializer,
    AssetSerializer,
    MaintenanceSerializer,
    ExpenseSerializer,
    NotificationSerializer,
    NotificationReadStatusSerializer,
    FamilyInvitationSerializer,
    FamilyJoinRequestSerializer,
)


def _build_warranty_notification_spec(asset, today=None):
    if not asset.warranty_expiry:
        return None

    today = today or timezone.localdate()
    days_remaining = (asset.warranty_expiry - today).days

    if days_remaining < 0:
        return (
            'expired',
            f'Warranty Expired: {asset.name}',
            f'The warranty for {asset.name} expired on {asset.warranty_expiry}.',
        )
    if days_remaining <= 30:
        return (
            '30_days',
            f'Warranty Expiring Soon: {asset.name}',
            (
                f'The warranty for {asset.name} expires on '
                f'{asset.warranty_expiry}. Please check the warranty details '
                'and plan any necessary service.'
            ),
        )
    return None


def sync_asset_warranty_notifications(
    asset,
    *,
    include_expired=True,
    today=None,
    expiry_changed=False,
    name_changed=False,
    ownership_changed=False,
    sync_cleanup=False,
    family_members=None,
):
    today = today or timezone.localdate()
    spec = _build_warranty_notification_spec(asset, today=today)

    if spec is None:
        if sync_cleanup:
            Notification.objects.filter(
                asset=asset,
                notification_type='warranty',
                is_read=False,
            ).delete()
        return 0

    reminder_stage, title, message = spec
    if reminder_stage == 'expired' and not include_expired:
        return 0

    if asset.ownership_type == 'personal':
        recipients = (
            [asset.owner]
            if asset.owner_id and asset.owner.family_id == asset.family_id
            else []
        )
    else:
        if family_members is None:
            recipients = list(User.objects.filter(family_id=asset.family_id))
        else:
            recipients = [u for u in family_members if u.family_id == asset.family_id]

    recipient_ids = {u.id for u in recipients}

    if sync_cleanup:
        Notification.objects.filter(
            asset=asset,
            notification_type='warranty',
            is_read=False,
        ).exclude(recipient_id__in=recipient_ids).delete()
        Notification.objects.filter(
            asset=asset,
            notification_type='warranty',
            is_read=False,
        ).exclude(reminder_stage=reminder_stage).delete()

    created_count = 0
    expiry_str = str(asset.warranty_expiry)

    for recipient in recipients:
        try:
            with transaction.atomic():
                notification, created = Notification.objects.get_or_create(
                    asset=asset,
                    recipient=recipient,
                    notification_type='warranty',
                    reminder_stage=reminder_stage,
                    defaults={
                        'family': asset.family,
                        'title': title,
                        'message': message,
                    },
                )
        except IntegrityError:
            notification = Notification.objects.get(
                asset=asset,
                recipient=recipient,
                notification_type='warranty',
                reminder_stage=reminder_stage,
            )
            created = False

        if created:
            created_count += 1
            continue

        date_is_stale = expiry_str not in (notification.message or '')
        title_is_stale = notification.title != title
        update_fields = []

        if expiry_changed or date_is_stale:
            notification.title = title
            notification.message = message
            notification.is_read = False
            update_fields.extend(['title', 'message', 'is_read'])
        elif name_changed or (title_is_stale and not ownership_changed):
            if notification.title != title or notification.message != message:
                notification.title = title
                notification.message = message
                update_fields.extend(['title', 'message'])

        if update_fields:
            notification.save(update_fields=update_fields)

    return created_count


class FamilyListCreateView(generics.ListCreateAPIView):

    serializer_class = FamilySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        if not user.family:
            return Family.objects.none()

        return Family.objects.filter(id=user.family.id)

    @transaction.atomic
    def perform_create(self, serializer):
        user = self.request.user

        if user.family:
            raise PermissionDenied(
                "You already belong to a family."
            )

        family = serializer.save()

        user.family = family
        user.is_family_admin = True
        user.save(update_fields=['family', 'is_family_admin'])




class FamilyInvitationCreateView(generics.CreateAPIView):

    serializer_class = FamilyInvitationSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        user = self.request.user

        if not user.family:
            raise PermissionDenied(
                "You must belong to a family to create invitations."
            )

        if not user.is_family_admin:
            raise PermissionDenied(
                "Only a family administrator can create invitations."
            )

        code = secrets.token_urlsafe(24)

        expires_at = timezone.now() + timedelta(days=7)

        serializer.save(
            family=user.family,
            created_by=user,
            code=code,
            expires_at=expires_at,
            is_active=True,
        )




class FamilyInvitationDeactivateView(generics.GenericAPIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        user = request.user

        if not user.family or not user.is_family_admin:
            raise PermissionDenied(
                "Only a family administrator can deactivate invitations."
            )

        invitation = FamilyInvitation.objects.filter(
            id=pk,
            family=user.family
        ).first()

        if not invitation:
            return Response(
                {'error': 'Invitation not found.'},
                status=404
            )

        if not invitation.is_active:
            return Response(
                {'message': 'Invitation is already inactive.'},
                status=400
            )

        invitation.is_active = False
        invitation.save(update_fields=['is_active'])

        return Response({
            'message': 'Invitation deactivated successfully.'
        })




class FamilyJoinRequestCreateView(generics.GenericAPIView):

    serializer_class = FamilyJoinRequestSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user

        if user.family:
            raise PermissionDenied(
                "You already belong to a family."
            )

        if not isinstance(request.data, dict):
            return Response({
                'error': 'Invalid request payload.'
            }, status=400)

        if 'code' in request.data:
            raw_code = request.data.get('code')
        elif 'invitation_code' in request.data:
            raw_code = request.data.get('invitation_code')
        else:
            return Response({
                'error': 'Invitation code is required.'
            }, status=400)

        if not isinstance(raw_code, str):
            return Response({
                'error': 'Invitation code must be a string.'
            }, status=400)

        code = raw_code.strip()

        if not code:
            return Response({
                'error': 'Invitation code is required.'
            }, status=400)

        invitation = FamilyInvitation.objects.filter(
            code=code,
            is_active=True,
            expires_at__gt=timezone.now()
        ).select_related('family').first()

        if not invitation:
            return Response({
                'error': 'Invalid, expired, or inactive invitation code.'
            }, status=400)

        existing_request = FamilyJoinRequest.objects.filter(
            family=invitation.family,
            user=user,
            status='pending'
        ).exists()

        if existing_request:
            return Response({
                'message': 'You already have a pending request for this family.'
            }, status=400)

        join_request = FamilyJoinRequest.objects.create(
            family=invitation.family,
            user=user,
            invitation=invitation
        )

        return Response(
            self.get_serializer(join_request).data,
            status=201
        )




class FamilyJoinRequestListView(generics.ListAPIView):

    serializer_class = FamilyJoinRequestSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        if not user.family or not user.is_family_admin:
            raise PermissionDenied(
                "Only a family administrator can view join requests."
            )

        return FamilyJoinRequest.objects.filter(
            family=user.family,
            status='pending'
        ).select_related('user', 'family').order_by('-requested_at')





class FamilyJoinRequestApproveView(generics.GenericAPIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        admin = request.user

        if not admin.family or not admin.is_family_admin:
            raise PermissionDenied(
                "Only a family administrator can approve requests."
            )

        with transaction.atomic():
            join_request = FamilyJoinRequest.objects.select_for_update().filter(
                id=pk,
                family=admin.family,
                status='pending'
            ).first()

            if not join_request:
                return Response({
                    'error': 'Pending join request not found.'
                }, status=404)

            member = User.objects.select_for_update().get(
                id=join_request.user_id
            )

            if member.family:
                return Response({
                    'error': 'This user already belongs to a family.'
                }, status=400)

            member.family = admin.family
            member.is_family_admin = False
            member.save(update_fields=['family', 'is_family_admin'])

            join_request.status = 'approved'
            join_request.reviewed_by = admin
            join_request.reviewed_at = timezone.now()
            join_request.save(update_fields=[
                'status',
                'reviewed_by',
                'reviewed_at'
            ])

        return Response({
            'message': f'{member.username} has successfully joined {admin.family.name}.'
        })





class FamilyJoinRequestRejectView(generics.GenericAPIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        admin = request.user

        if not admin.family or not admin.is_family_admin:
            raise PermissionDenied(
                "Only a family administrator can reject requests."
            )

        with transaction.atomic():
            join_request = FamilyJoinRequest.objects.select_for_update().filter(
                id=pk,
                family=admin.family,
                status='pending'
            ).first()

            if not join_request:
                return Response({
                    'error': 'Pending join request not found.'
                }, status=404)

            join_request.status = 'rejected'
            join_request.reviewed_by = admin
            join_request.reviewed_at = timezone.now()
            join_request.save(update_fields=[
                'status',
                'reviewed_by',
                'reviewed_at'
            ])

        return Response({
            'message': 'Join request rejected successfully.'
        })


class FamilyMembersView(generics.ListAPIView):

    serializer_class = FamilyMemberSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        if user.family:
            return user.family.members.all()

        return user.__class__.objects.none()






class AssetListCreateView(generics.ListCreateAPIView):

    serializer_class = AssetSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        if not user.family:
            return Asset.objects.none()

        return Asset.objects.filter(family=user.family)

    def perform_create(self, serializer):
        user = self.request.user

        if not user.family:
            raise PermissionDenied(
                "You must belong to a family before adding assets."
            )

        ownership_type = serializer.validated_data.get(
            'ownership_type', 'personal'
        )

        owner = serializer.validated_data.get('owner')
        purchased_by = serializer.validated_data.get('purchased_by')

        if ownership_type == 'personal':
            owner = owner or user

            if owner.id != user.id and not user.is_family_admin:
                raise PermissionDenied(
                    "Only a family administrator can assign a new personal asset to another family member."
                )

            if owner.family_id != user.family_id:
                raise ValidationError({
                    'owner': 'The asset owner must belong to your family.'
                })

        else:
            if owner is not None:
                raise ValidationError({
                    'owner': 'Shared assets cannot have a personal owner.'
                })
            owner = None

        purchased_by = purchased_by or user

        if purchased_by.family_id != user.family_id:
            raise ValidationError({
                'purchased_by': 'The purchaser must belong to your family.'
            })

        asset = serializer.save(
            family=user.family,
            owner=owner,
            purchased_by=purchased_by
        )

        # Create an immediate warranty notification if expiry is within 30 days or already expired
        sync_asset_warranty_notifications(asset, include_expired=True)


class AssetDetailView(generics.RetrieveUpdateDestroyAPIView):

    serializer_class = AssetSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        if not user.family:
            return Asset.objects.none()

        return Asset.objects.filter(family=user.family)

    def update(self, request, *args, **kwargs):
        asset = self.get_object()
        user = request.user

        if asset.ownership_type == 'personal' and asset.owner != user:
            raise PermissionDenied(
                "Only the asset owner can edit this personal asset."
            )

        return super().update(request, *args, **kwargs)

    def perform_update(self, serializer):
        user = self.request.user
        instance = serializer.instance

        ownership_type = serializer.validated_data.get(
            'ownership_type',
            instance.ownership_type
        )

        owner_provided = 'owner' in serializer.validated_data
        owner = serializer.validated_data.get(
            'owner',
            instance.owner
        )

        purchased_by = serializer.validated_data.get(
            'purchased_by',
            instance.purchased_by
        )

        # Only family admins may change ownership type or assign an owner to a shared asset.
        if not user.is_family_admin:
            if ownership_type != instance.ownership_type:
                raise PermissionDenied(
                    "Only a family administrator can change asset ownership type."
                )
            if instance.ownership_type == 'shared' and owner_provided and owner is not None:
                raise PermissionDenied(
                    "Only a family administrator can assign an owner to a shared asset."
                )

        # Reject non-null owner whenever the resulting asset is shared.
        if ownership_type == 'shared':
            if owner_provided and serializer.validated_data.get('owner') is not None:
                raise ValidationError({
                    'owner': 'Shared assets cannot have a personal owner.'
                })
            owner = None

        # Validate personal assets and enforce no ordinary owner transfers.
        elif ownership_type == 'personal':
            if not owner:
                raise ValidationError({
                    'owner': 'Please select an owner for this personal asset.'
                })

            if owner.family_id != user.family_id:
                raise ValidationError({
                    'owner': 'The asset owner must belong to your family.'
                })

            if instance.ownership_type == 'personal' and owner.id != instance.owner_id:
                raise PermissionDenied(
                    "Personal asset owner cannot be changed while editing an asset."
                )

        # Purchaser must belong to the same family.
        if purchased_by and purchased_by.family_id != user.family_id:
            raise ValidationError({
                'purchased_by': 'The purchaser must belong to your family.'
            })

        prev_name = instance.name
        prev_expiry = instance.warranty_expiry
        prev_ownership_type = instance.ownership_type
        prev_owner_id = instance.owner_id

        updated_asset = serializer.save(
            ownership_type=ownership_type,
            owner=owner,
            purchased_by=purchased_by
        )

        name_changed = updated_asset.name != prev_name
        expiry_changed = updated_asset.warranty_expiry != prev_expiry
        ownership_changed = (
            updated_asset.ownership_type != prev_ownership_type
            or updated_asset.owner_id != prev_owner_id
        )

        if name_changed or expiry_changed or ownership_changed:
            sync_asset_warranty_notifications(
                updated_asset,
                include_expired=True,
                expiry_changed=expiry_changed,
                name_changed=name_changed,
                ownership_changed=ownership_changed,
                sync_cleanup=True,
            )

    def destroy(self, request, *args, **kwargs):
        asset = self.get_object()
        user = request.user

        if asset.ownership_type == 'personal' and asset.owner != user:
            raise PermissionDenied(
                "Only the asset owner can delete this personal asset."
            )

        if asset.ownership_type == 'shared' and not user.is_family_admin:
            raise PermissionDenied(
                "Only a family administrator can delete shared assets."
            )

        return super().destroy(request, *args, **kwargs)





def _ensure_maintenance_asset_permission(user, asset, action_label="manage"):
    if asset.ownership_type == 'personal' and asset.owner_id != user.id:
        raise PermissionDenied(
            f"Only the owner of a personal asset can {action_label} its maintenance tasks."
        )


class MaintenanceListCreateView(generics.ListCreateAPIView):
    serializer_class = MaintenanceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        if not user.family:
            return Maintenance.objects.none()

        return Maintenance.objects.filter(family=user.family).select_related('asset')

    def perform_create(self, serializer):
        user = self.request.user

        if not user.family:
            raise PermissionDenied(
                "You must belong to a family before adding maintenance tasks."
            )

        asset = serializer.validated_data.get('asset')
        _ensure_maintenance_asset_permission(user, asset, action_label="create")

        # Save the maintenance task
        task = serializer.save(
            family=user.family,
            created_by=user
        )

        # Select who should receive the notification
        if task.asset.ownership_type == 'personal':
            recipients = [task.asset.owner] if task.asset.owner else []
        else:
            recipients = User.objects.filter(family=user.family)

        # Create an immediate notification
        for recipient in recipients:
            Notification.objects.get_or_create(
                maintenance=task,
                recipient=recipient,
                reminder_stage='created',
                defaults={
                    'family': user.family,
                    'title': f'Maintenance Task Added: {task.title}',
                    'message': (
                        f'{task.title} has been added for '
                        f'{task.asset.name}. '
                        f'Due date: {task.due_date}.'
                    ),
                    'notification_type': 'maintenance',
                }
            )


class MaintenanceDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = MaintenanceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        if not user.family:
            return Maintenance.objects.none()

        return Maintenance.objects.filter(family=user.family).select_related('asset')

    def update(self, request, *args, **kwargs):
        maintenance = self.get_object()
        _ensure_maintenance_asset_permission(
            request.user, maintenance.asset, action_label="update"
        )
        return super().update(request, *args, **kwargs)

    def perform_update(self, serializer):
        user = self.request.user
        instance = serializer.instance
        new_asset = serializer.validated_data.get('asset', instance.asset)

        _ensure_maintenance_asset_permission(user, instance.asset, action_label="update")
        if new_asset.id != instance.asset_id:
            _ensure_maintenance_asset_permission(user, new_asset, action_label="assign")

        serializer.save()

    def destroy(self, request, *args, **kwargs):
        maintenance = self.get_object()
        user = request.user
        asset = maintenance.asset

        if asset.ownership_type == 'personal':
            _ensure_maintenance_asset_permission(user, asset, action_label="delete")
        elif not user.is_family_admin:
            raise PermissionDenied(
                "Only a family administrator can delete shared asset maintenance tasks."
            )

        return super().destroy(request, *args, **kwargs)








class ExpenseListCreateView(generics.ListCreateAPIView):
    serializer_class = ExpenseSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        if not user.family:
            return Expense.objects.none()

        return Expense.objects.filter(family=user.family)
    def perform_create(self, serializer):
        user = self.request.user

        if not user.family:
            raise PermissionDenied(
                "You must belong to a family before adding expenses."
            )

        paid_by = serializer.validated_data.get('paid_by', user)

        if paid_by.family_id != user.family_id:
            raise PermissionDenied(
                "The payer must belong to your family."
            )

        serializer.save(
            family=user.family,
            paid_by=paid_by
        )
    

class ExpenseDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ExpenseSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        if not user.family:
            return Expense.objects.none()

        return Expense.objects.filter(family=user.family)

    def update(self, request, *args, **kwargs):
        expense = self.get_object()
        user = request.user

        if not user.is_family_admin and expense.paid_by_id != user.id:
            raise PermissionDenied(
                "Only the expense payer or a family administrator can edit this expense."
            )

        return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        self.get_object()
        user = request.user

        if not user.is_family_admin:
            raise PermissionDenied(
                "Only a family administrator can delete expenses."
            )

        return super().destroy(request, *args, **kwargs)








class WarrantyListView(generics.ListAPIView):
    serializer_class = AssetSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        if not user.family:
            return Asset.objects.none()

        return Asset.objects.filter(
            family=user.family,
            warranty_expiry__isnull=False
        ).order_by('warranty_expiry')









class FamilyDashboardView(generics.GenericAPIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
  

        user = request.user

        if not user.family:
            return Response({
                'message': 'You are not connected to a family yet.'
            })

        family = user.family
        today = timezone.localdate()

        assets = Asset.objects.filter(family=family)
        expenses = Expense.objects.filter(family=family)
        maintenance = Maintenance.objects.filter(family=family)

        return Response({
            'family_name': family.name,
            'total_assets': assets.count(),
            'total_expenses': expenses.aggregate(total=Sum('amount'))['total'] or 0,
            'total_expense_records': expenses.count(),
            'pending_maintenance': maintenance.filter(status='pending').count(),
            'in_progress_maintenance': maintenance.filter(status='in_progress').count(),
            'completed_maintenance': maintenance.filter(status='completed').count(),
            'assets_with_warranty': assets.filter(warranty_expiry__isnull=False).count(),
            'upcoming_maintenance': maintenance.filter(due_date__gte=today, status__in=['pending', 'in_progress']).count(),
        })







class NotificationListCreateView(generics.ListAPIView):
    """List-only endpoint for authenticated user's own notifications (POST disabled)."""
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        if not user.family:
            return Notification.objects.none()

        return Notification.objects.filter(
            recipient=user,
            family=user.family
        ).order_by('-created_at')


class NotificationDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'patch', 'head', 'options']

    def get_queryset(self):
        user = self.request.user

        if not user.family:
            return Notification.objects.none()

        return Notification.objects.filter(
            recipient=user,
            family=user.family
        )

    def get_serializer_class(self):
        if self.request.method == 'PATCH':
            return NotificationReadStatusSerializer
        return NotificationSerializer

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        return Response(NotificationSerializer(instance).data)










class WarrantyAlertView(generics.GenericAPIView):
    serializer_class = AssetSerializer
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        if not user.family:
            return Response({
                'message': 'You are not connected to a family yet.'
            })

        today = timezone.localdate()
        end_date = today + timedelta(days=30)

        assets = Asset.objects.filter(
            family=user.family,
            warranty_expiry__gte=today,
            warranty_expiry__lte=end_date
        ).order_by('warranty_expiry')

        return Response({
            'count': assets.count(),
            'warranty_alerts': self.get_serializer(assets, many=True).data
        })





    







class WarrantyNotificationGenerateView(generics.GenericAPIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user

        if not user.family:
            return Response({
                'message': 'You are not connected to a family yet.'
            })

        today = timezone.localdate()
        end_date = today + timedelta(days=30)

        assets = Asset.objects.filter(
            family=user.family,
            warranty_expiry__gte=today,
            warranty_expiry__lte=end_date
        ).select_related('family', 'owner')

        family_members = list(User.objects.filter(family=user.family))
        created_count = 0

        for asset in assets:
            created_count += sync_asset_warranty_notifications(
                asset,
                include_expired=False,
                today=today,
                family_members=family_members,
            )

        return Response({
            'message': 'Warranty notification check completed.',
            'assets_checked': assets.count(),
            'notifications_created': created_count
        })


    

class MaintenanceNotificationGenerateView(generics.GenericAPIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user

        if not user.family:
            return Response({
                'message': 'You are not connected to a family yet.'
            })

        today = timezone.localdate()

        reminder_days = {
            30: '30_days',
            7: '7_days',
            3: '3_days',
            1: '1_day',
            0: 'due_today',
        }

        tasks = Maintenance.objects.filter(
            family=user.family,
            status__in=['pending', 'in_progress']
        ).select_related('asset', 'asset__owner')

        created_count = 0

        for task in tasks:
            days_until_due = (task.due_date - today).days

            if days_until_due in reminder_days:
                stage = reminder_days[days_until_due]
            elif days_until_due < 0:
                stage = 'overdue'
            else:
                continue

            if task.asset.ownership_type == 'personal':
                recipients = [task.asset.owner] if task.asset.owner else []
            else:
                recipients = User.objects.filter(family=task.family)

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
                    }
                )

                if created:
                    created_count += 1

        return Response({
            'message': 'Maintenance reminder check completed.',
            'tasks_checked': tasks.count(),
            'notifications_created': created_count
        })
