
from django.contrib import admin
from .models import Report


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'reporter',
        'reported_listing',
        'reported_user',
        'reason',
        'status',
        'created_at',
    )

    search_fields = (
        'reporter__phone_number',
        'reported_user__phone_number',
        'reported_listing__title',
        'description',
    )

    list_filter = (
        'status',
        'reason',
        'created_at',
    )

    readonly_fields = ('created_at', 'updated_at')

    list_editable = ('status',)
