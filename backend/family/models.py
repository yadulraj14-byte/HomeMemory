from decimal import Decimal
from django.db import models
from django.core.validators import MinValueValidator
# Create your models here.
class Family(models.Model):

  name = models.CharField(max_length=100)
  created_at = models.DateTimeField(auto_now_add=True)

  def __str__(self):
    return self.name



class FamilyInvitation(models.Model):
    family = models.ForeignKey(
        Family,
        on_delete=models.CASCADE,
        related_name='invitations'
    )
    code = models.CharField(max_length=32, unique=True)
    created_by = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name='created_family_invitations'
    )
    expires_at = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.family.name} - {self.code}'


class FamilyJoinRequest(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]

    family = models.ForeignKey(
        Family,
        on_delete=models.CASCADE,
        related_name='join_requests'
    )
    user = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name='family_join_requests'
    )
    invitation = models.ForeignKey(
        FamilyInvitation,
        on_delete=models.PROTECT,
        related_name='join_requests'
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )
    requested_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_family_requests'
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['family', 'user'],
                condition=models.Q(status='pending'),
                name='unique_pending_family_join_request'
            )
        ]

    def __str__(self):
        return f'{self.user.username} - {self.family.name} ({self.status})'








class Asset(models.Model):

    OWNERSHIP_CHOICES = [
        ('personal', 'Personal'),
        ('shared', 'Shared Family Asset'),
    ]

    CATEGORY_CHOICES = [
        ('electronics', 'Electronics'),
        ('appliances', 'Home Appliances'),
        ('furniture', 'Furniture'),
        ('vehicles', 'Vehicles'),
        ('other', 'Other'),
    ]

    family = models.ForeignKey(Family, on_delete=models.CASCADE, related_name='assets')
    ownership_type = models.CharField(max_length=20, choices=OWNERSHIP_CHOICES, default='personal')
    owner = models.ForeignKey('users.User', on_delete=models.CASCADE, related_name='assets', null=True, blank=True)
    purchased_by = models.ForeignKey('users.User', on_delete=models.SET_NULL, related_name='purchased_assets', null=True, blank=True)
    name = models.CharField(max_length=100)
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES, default='other')
    brand = models.CharField(max_length=100, blank=True)
    purchase_date = models.DateField(null=True, blank=True)
    purchase_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    warranty_expiry = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name







class Maintenance(models.Model):

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
    ]

    family = models.ForeignKey(Family, on_delete=models.CASCADE, related_name='maintenance_tasks')
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name='maintenance_tasks')
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    due_date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    cost = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True,validators=[MinValueValidator(0)])
    created_by = models.ForeignKey('users.User', on_delete=models.SET_NULL, null=True, related_name='created_maintenance_tasks')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title





class Expense(models.Model):

    CATEGORY_CHOICES = [
        ('utilities', 'Utilities'),
        ('groceries', 'Groceries'),
        ('maintenance', 'Maintenance'),
        ('repairs', 'Repairs'),
        ('furniture', 'Furniture'),
        ('other', 'Other'),
    ]

    family = models.ForeignKey(Family, on_delete=models.CASCADE, related_name='expenses')
    title = models.CharField(max_length=150)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='other')
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    expense_date = models.DateField()
    description = models.TextField(blank=True)
    paid_by = models.ForeignKey('users.User', on_delete=models.SET_NULL, null=True, related_name='paid_expenses')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title
















class Notification(models.Model):
    NOTIFICATION_TYPES = [
        ('maintenance', 'Maintenance'),
        ('warranty', 'Warranty'),
        ('expense', 'Expense'),
        ('general', 'General'),
    ]

    family = models.ForeignKey(Family, on_delete=models.CASCADE, related_name='notifications')
    recipient = models.ForeignKey('users.User', on_delete=models.CASCADE, related_name='notifications')
    asset = models.ForeignKey('family.Asset', on_delete=models.SET_NULL, null=True, blank=True, related_name='notifications')
    maintenance = models.ForeignKey('family.Maintenance', on_delete=models.CASCADE, null=True, blank=True, related_name='notifications')
    title = models.CharField(max_length=150)
    message = models.TextField()
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES, default='general')
    reminder_stage = models.CharField(max_length=20, blank=True, default='')
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['maintenance', 'recipient', 'reminder_stage'],
                condition=models.Q(maintenance__isnull=False),
                name='unique_maintenance_reminder_per_recipient_stage'
            ),
            models.UniqueConstraint(
                fields=['asset', 'recipient', 'notification_type', 'reminder_stage'],
                condition=models.Q(asset__isnull=False, notification_type='warranty'),
                name='unique_warranty_notification_per_asset_recipient_stage'
            ),
        ]

    def __str__(self):
        return self.title