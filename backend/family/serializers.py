
from rest_framework import serializers
from .models import Family,Asset,Maintenance,Expense,Notification,FamilyInvitation,FamilyJoinRequest
from users.models import User
from django.utils import timezone
from decimal import Decimal
class FamilySerializer(serializers.ModelSerializer):

    class Meta:
        model = Family
        fields = ['id', 'name', 'created_at']
        read_only_fields = ['id', 'created_at']


class FamilyMemberSerializer(serializers.ModelSerializer):

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'first_name',
            'last_name',
            'family_role',
            'phone',
            'profile_picture',
        ]




class AssetSerializer(serializers.ModelSerializer):
    owner_name = serializers.SerializerMethodField()
    owner_username = serializers.CharField(source='owner.username', read_only=True, allow_null=True)
    owner_role = serializers.CharField(source='owner.family_role', read_only=True, allow_null=True)
    purchased_by_name = serializers.SerializerMethodField()
    purchase_price = serializers.DecimalField(
    max_digits=10,
    decimal_places=2,
    min_value=Decimal('0.01'),
    required=False,
    allow_null=True
)

    class Meta:
        model = Asset
        fields = [
            'id',
            'family',
            'ownership_type',
            'owner',
            'owner_name',
            'owner_username',
            'owner_role',
            'purchased_by',
            'purchased_by_name',
            'name',
            'category',
            'brand',
            'purchase_date',
            'purchase_price',
            'warranty_expiry',
            'notes',
            'created_at',
        ]
        read_only_fields = [
            'id',
            'created_at',
            'family',
            'owner_name',
            'owner_username',
            'owner_role',
            'purchased_by_name',
    ]

    def get_owner_name(self, obj):
        if not obj.owner:
            return 'Shared Family Asset'

        full_name = f'{obj.owner.first_name} {obj.owner.last_name}'.strip()
        return full_name or obj.owner.username

    def get_purchased_by_name(self, obj):
        if not obj.purchased_by:
            return None

        full_name = f'{obj.purchased_by.first_name} {obj.purchased_by.last_name}'.strip()
        return full_name or obj.purchased_by.username

    def validate_owner(self, value):
        request = self.context.get('request')
        if value and request and request.user.family_id and value.family_id != request.user.family_id:
            raise serializers.ValidationError(
                "The asset owner must belong to your family."
            )
        return value

    def validate_purchased_by(self, value):
        request = self.context.get('request')
        if value and request and request.user.family_id and value.family_id != request.user.family_id:
            raise serializers.ValidationError(
                "The purchaser must belong to your family."
            )
        return value

    def validate_purchase_date(self, value):
        if value and value > timezone.localdate():
            raise serializers.ValidationError(
             "Purchase date cannot be in the future."
            )
        return value

    def validate(self, attrs):
        purchase_date = attrs.get(
            'purchase_date',
            self.instance.purchase_date if self.instance else None
        )
        warranty_expiry = attrs.get(
            'warranty_expiry',
             self.instance.warranty_expiry if self.instance else None
        )

        if purchase_date and warranty_expiry:
            if warranty_expiry < purchase_date:
                raise serializers.ValidationError({
                    'warranty_expiry': 'Warranty expiry cannot be earlier than purchase date.'
                })

        return attrs





class MaintenanceSerializer(serializers.ModelSerializer):

    class Meta:
        model = Maintenance
        fields = [
            'id',
            'family',
            'asset',
            'title',
            'description',
            'due_date',
            'status',
            'cost',
            'created_by',
            'created_at'
        ]
        read_only_fields = [
            'id',
            'family',
            'created_by',
            'created_at'
        ]

    def validate_asset(self, value):
        request = self.context.get('request')

        if request and request.user.family_id != value.family_id:
            raise serializers.ValidationError(
                "The selected asset must belong to your family."
            )

        return value



class ExpenseSerializer(serializers.ModelSerializer):
    paid_by_name = serializers.SerializerMethodField()

    paid_by = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        required=False
    )

    class Meta:
        model = Expense
        fields = [
            'id',
            'family',
            'title',
            'category',
            'amount',
            'expense_date',
            'description',
            'paid_by',
            'paid_by_name',
            'created_at',
        ]
        read_only_fields = [
            'id',
            'family',
            'paid_by_name',
            'created_at',
        ]

    def get_paid_by_name(self, obj):
        if obj.paid_by:
            full_name = obj.paid_by.get_full_name().strip()
            return full_name or obj.paid_by.username
        return 'Unknown'

    def validate_paid_by(self, value):
        request = self.context.get('request')

        if request and value.family_id != request.user.family_id:
            raise serializers.ValidationError(
                "The payer must belong to your family."
            )

        return value

    def validate_expense_date(self, value):
        if value > timezone.localdate():
            raise serializers.ValidationError(
                "Expense date cannot be in the future."
            )
        return value




class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = [
            'id',
            'family',
            'recipient',
            'asset',
            'maintenance',
            'title',
            'message',
            'notification_type',
            'reminder_stage',
            'is_read',
            'created_at',
        ]
        read_only_fields = [
            'id',
            'family',
            'recipient',
            'asset',
            'maintenance',
            'title',
            'message',
            'notification_type',
            'reminder_stage',
            'created_at',
        ]


class NotificationReadStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ['is_read']

    def validate(self, attrs):
        allowed_fields = {'is_read'}
        unexpected = sorted(set(self.initial_data.keys()) - allowed_fields)
        if unexpected:
            raise serializers.ValidationError({
                field: 'This notification field cannot be modified.'
                for field in unexpected
            })
        return attrs








class FamilyInvitationSerializer(serializers.ModelSerializer):
    class Meta:
        model = FamilyInvitation
        fields = [
            'id',
            'family',
            'code',
            'expires_at',
            'is_active',
            'created_at',
        ]
        read_only_fields = [
            'id',
            'family',
            'code',
            'expires_at',
            'is_active',
            'created_at',
        ]


class FamilyJoinRequestSerializer(serializers.ModelSerializer):
    username = serializers.CharField(
        source='user.username',
        read_only=True
    )
    first_name = serializers.CharField(
        source='user.first_name',
        read_only=True
    )
    last_name = serializers.CharField(
        source='user.last_name',
        read_only=True
    )
    family_role = serializers.CharField(
        source='user.family_role',
        read_only=True
    )

    class Meta:
        model = FamilyJoinRequest
        fields = [
            'id',
            'family',
            'user',
            'username',
            'first_name',
            'last_name',
            'family_role',
            'invitation',
            'status',
            'requested_at',
            'reviewed_at',
            'reviewed_by',
        ]
        read_only_fields = [
            'id',
            'family',
            'user',
            'username',
            'first_name',
            'last_name',
            'family_role',
            'invitation',
            'status',
            'requested_at',
            'reviewed_at',
            'reviewed_by',
        ]
