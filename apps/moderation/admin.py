
from django.contrib import admin
from .models import ModerationLog


@admin.register(ModerationLog)
class ModerationLogAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'listing',
        'moderator',
        'action',
        'created_at',
    )

    search_fields = (
        'listing__title',
        'moderator__phone_number',
        'note',
    )

    list_filter = (
        'action',
        'created_at',
    )

    readonly_fields = ('created_at',)
