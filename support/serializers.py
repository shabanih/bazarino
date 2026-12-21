
from rest_framework import serializers
from .models import SupportTicket, SupportMessage


class SupportMessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.SerializerMethodField()

    class Meta:
        model = SupportMessage
        fields = (
            'id',
            'sender',
            'sender_name',
            'message',
            'attachment',
            'is_read',
            'created_at',
        )
        read_only_fields = (
            'id',
            'sender',
            'sender_name',
            'is_read',
            'created_at',
        )

    def get_sender_name(self, obj):
        if obj.sender.is_staff:
            return 'پشتیبانی بازارینو'

        full_name = f'{obj.sender.first_name} {obj.sender.last_name}'.strip()
        return full_name or obj.sender.phone_number


class SupportTicketSerializer(serializers.ModelSerializer):
    messages = SupportMessageSerializer(many=True, read_only=True)
    topic_display = serializers.CharField(
        source='get_topic_display',
        read_only=True
    )
    status_display = serializers.CharField(
        source='get_status_display',
        read_only=True
    )

    class Meta:
        model = SupportTicket
        fields = (
            'id',
            'subject',
            'topic',
            'topic_display',
            'status',
            'status_display',
            'messages',
            'created_at',
            'updated_at',
        )
        read_only_fields = (
            'id',
            'status',
            'messages',
            'created_at',
            'updated_at',
        )


class SupportMessageCreateSerializer(serializers.ModelSerializer):

    class Meta:
        model = SupportMessage
        fields = ('message', 'attachment')

    def validate_message(self, value):
        if not value.strip():
            raise serializers.ValidationError('متن پیام نمی‌تواند خالی باشد.')
        return value.strip()

    def validate_attachment(self, value):
        if value:
            if value.size > 5 * 1024 * 1024:
                raise serializers.ValidationError(
                    'حجم تصویر نباید بیشتر از ۵ مگابایت باشد.'
                )

            allowed_extensions = ['jpg', 'jpeg', 'png', 'webp']
            extension = value.name.rsplit('.', 1)[-1].lower()

            if extension not in allowed_extensions:
                raise serializers.ValidationError(
                    'فرمت تصویر معتبر نیست.'
                )

        return value
