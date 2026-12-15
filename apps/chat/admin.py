
from django.contrib import admin
from .models import Conversation, Message


class MessageInline(admin.TabularInline):
    model = Message
    extra = 0
    readonly_fields = ('created_at',)


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'listing',
        'buyer',
        'seller',
        'created_at',
        'updated_at',
    )

    search_fields = (
        'listing__title',
        'buyer__phone_number',
        'seller__phone_number',
    )

    list_filter = ('created_at',)
    inlines = [MessageInline]


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'conversation',
        'sender',
        'is_read',
        'created_at',
    )

    search_fields = (
        'body',
        'sender__phone_number',
        'conversation__listing__title',
    )

    list_filter = ('is_read', 'created_at')
