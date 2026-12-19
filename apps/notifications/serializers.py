from rest_framework import serializers
from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):

    notification_type_display = serializers.CharField(
        source='get_notification_type_display',
        read_only=True
    )

    related_listing_title = serializers.CharField(
        source='related_listing.title',
        read_only=True
    )

    class Meta:
        model = Notification
        fields = [
            'id',
            'notification_type',
            'notification_type_display',
            'title',
            'message',
            'related_listing',
            'related_listing_title',
            'related_conversation',
            'is_read',
            'created_at',
        ]

        read_only_fields = fields