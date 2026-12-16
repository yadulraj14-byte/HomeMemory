
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = (
        'id',
        'username',
        'email',
        'first_name',
        'last_name',
        'family_role',
        'family',
        'is_staff',
    )

    list_filter = ('family_role', 'is_staff', 'is_active')
    fieldsets = UserAdmin.fieldsets + (
    ('Family Information', {'fields': ('family', 'family_role', 'phone', 'profile_picture')}),
)
    search_fields = ('username', 'email', 'first_name', 'last_name')
