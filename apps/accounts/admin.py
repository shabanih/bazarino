
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):

    ordering = ('-date_joined',)

    list_display = (
        'phone_number',
        'first_name',
        'last_name',
        'is_phone_verified',
        'is_staff',
        'is_active',
    )

    list_filter = (
        'is_phone_verified',
        'is_staff',
        'is_active',
        'date_joined',
    )

    search_fields = (
        'phone_number',
        'first_name',
        'last_name',
    )

    fieldsets = (
        ('اطلاعات ورود', {
            'fields': ('phone_number', 'password')
        }),
        ('اطلاعات شخصی', {
            'fields': (
                'first_name',
                'last_name',
                'email',
                'avatar',
                'province',
                'city',
                'neighborhood',
            )
        }),
        ('وضعیت حساب', {
            'fields': (
                'is_active',
                'is_phone_verified',
            )
        }),
        ('دسترسی‌ها', {
            'fields': (
                'is_staff',
                'is_superuser',
                'groups',
                'user_permissions',
            )
        }),
        ('اطلاعات زمانی', {
            'fields': (
                'last_login',
                'date_joined',
            )
        }),
    )

    add_fieldsets = (
        ('ایجاد کاربر جدید', {
            'classes': ('wide',),
            'fields': (
                'phone_number',
                'password1',
                'password2',
                'is_staff',
                'is_active',
            ),
        }),
    )
