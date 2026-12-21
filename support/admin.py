
from django.contrib import admin
from django.utils import timezone

from .models import SupportTicket, SupportMessage


class SupportMessageInline(admin.TabularInline):
    model = SupportMessage
    extra = 1
    fields = ('sender', 'message', 'attachment', 'is_read', 'created_at')
    readonly_fields = ('created_at',)


@admin.register(SupportTicket)
class SupportTicketAdmin(admin.ModelAdmin):
    list_display = (
        'subject',
        'user',
        'topic',
        'status',
        'created_at',
        'updated_at',
    )

    list_filter = ('status', 'topic', 'created_at')

    search_fields = (
        'subject',
        'user__phone_number',
        'user__first_name',
        'user__last_name',
    )

    readonly_fields = ('user', 'created_at', 'updated_at')

    inlines = [SupportMessageInline]

    ordering = ('-updated_at',)


@admin.register(SupportMessage)
class SupportMessageAdmin(admin.ModelAdmin):
    list_display = (
        'ticket',
        'sender',
        'is_read',
        'created_at',
    )

    list_filter = ('is_read', 'created_at')

    search_fields = (
        'message',
        'ticket__subject',
        'sender__phone_number',
    )

    readonly_fields = ('created_at',)

    def save_model(self, request, obj, form, change):
        is_new = not obj.pk

        if is_new and not obj.sender_id:
            obj.sender = request.user

        super().save_model(request, obj, form, change)

        if is_new and obj.sender.is_staff:
            ticket = obj.ticket

            ticket.status = SupportTicket.Status.ANSWERED
            ticket.save(update_fields=['status', 'updated_at'])

            from apps.notifications.models import Notification

            Notification.objects.create(
                user=ticket.user,
                notification_type='support_reply',
                title='پاسخ جدید از پشتیبانی بازارینو',
                message=f'پشتیبانی بازارینو به درخواست «{ticket.subject}» پاسخ داده است.'
            )

    def save_formset(self, request, form, formset, change):
        instances = formset.save(commit=False)

        for obj in formset.deleted_objects:
            obj.delete()

        from apps.notifications.models import Notification

        for obj in instances:
            is_new = obj.pk is None

            if is_new and not obj.sender_id:
                obj.sender = request.user

            obj.save()

            if is_new and obj.sender.is_staff:
                ticket = obj.ticket

                ticket.status = SupportTicket.Status.ANSWERED
                ticket.save(update_fields=['status', 'updated_at'])

                Notification.objects.create(
                    user=ticket.user,
                    notification_type='support_reply',
                    title='پاسخ جدید از پشتیبانی بازارینو',
                    message=(
                        f'پشتیبانی بازارینو به درخواست '
                        f'«{ticket.subject}» پاسخ داده است.'
                    )
                )

        formset.save_m2m()

