from rest_framework import serializers

from .models import Conversation, Message


class MessageSerializer(serializers.ModelSerializer):
    sender_phone = serializers.CharField(
        source='sender.phone_number',
        read_only=True
    )

    class Meta:
        model = Message
        fields = [
            'id',
            'conversation',
            'sender',
            'sender_phone',
            'body',
            'is_read',
            'created_at',
        ]
        read_only_fields = [
            'id',
            'conversation',
            'sender',
            'is_read',
            'created_at',
        ]

    def validate_body(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                'متن پیام نمی‌تواند خالی باشد.'
            )

        if len(value) > 5000:
            raise serializers.ValidationError(
                'متن پیام نمی‌تواند بیشتر از ۵۰۰۰ کاراکتر باشد.'
            )

        return value


class ConversationSerializer(serializers.ModelSerializer):
    listing_title = serializers.CharField(
        source='listing.title',
        read_only=True
    )

    buyer_phone = serializers.CharField(
        source='buyer.phone_number',
        read_only=True
    )

    seller_phone = serializers.CharField(
        source='seller.phone_number',
        read_only=True
    )

    last_message = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()

    class Meta:
        model = Conversation
        fields = [
            'id',
            'listing',
            'listing_title',
            'buyer',
            'buyer_phone',
            'seller',
            'seller_phone',
            'last_message',
            'created_at',
            'updated_at',
            'unread_count',
        ]
        read_only_fields = [
            'id',
            'buyer',
            'seller',
            'created_at',
            'updated_at',
        ]

    def get_last_message(self, obj):
        message = obj.messages.order_by('-created_at').first()

        if not message:
            return None

        return {
            'id': message.id,
            'sender': message.sender_id,
            'body': message.body,
            'created_at': message.created_at,
        }

    def get_unread_count(self, obj):
        user = self.context['request'].user

        return obj.messages.filter(
            is_read=False
        ).exclude(
            sender=user
        ).count()