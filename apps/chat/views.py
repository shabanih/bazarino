from django.db.models import Q
from django.shortcuts import get_object_or_404

from rest_framework import generics, permissions, status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from apps.listings.models import Listing
from .models import Conversation, Message
from .serializers import ConversationSerializer, MessageSerializer
from ..notifications.models import Notification


class ConversationListCreateView(generics.ListCreateAPIView):
    serializer_class = ConversationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Conversation.objects.filter(
            Q(buyer=self.request.user, buyer_archived=False) |
            Q(seller=self.request.user, seller_archived=False)
        ).select_related(
            'listing',
            'buyer',
            'seller',
        ).order_by('-updated_at')

    def perform_create(self, serializer):
        listing = serializer.validated_data['listing']

        if listing.status != Listing.Status.PUBLISHED:
            raise ValidationError(
                'فقط برای آگهی‌های منتشرشده می‌توانید گفتگو ایجاد کنید.'
            )

        if listing.seller_id == self.request.user.id:
            raise ValidationError(
                'نمی‌توانید با خودتان گفتگو ایجاد کنید.'
            )

        conversation, created = Conversation.objects.get_or_create(
            listing=listing,
            buyer=self.request.user,
            defaults={
                'seller': listing.seller,
            }
        )

        serializer.instance = conversation


class ArchiveConversationView(generics.GenericAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, *args, **kwargs):
        conversation = get_object_or_404(
            Conversation.objects.filter(
                Q(buyer=request.user) |
                Q(seller=request.user)
            ),
            pk=kwargs['conversation_id']
        )

        if conversation.buyer_id == request.user.id:
            conversation.buyer_archived = True
            conversation.save(update_fields=['buyer_archived'])
        else:
            conversation.seller_archived = True
            conversation.save(update_fields=['seller_archived'])

        return Response({
            'detail': 'گفتگو با موفقیت آرشیو شد.'
        }, status=status.HTTP_200_OK)


class UnarchiveConversationView(generics.GenericAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, *args, **kwargs):
        conversation = get_object_or_404(
            Conversation.objects.filter(
                Q(buyer=request.user) |
                Q(seller=request.user)
            ),
            pk=kwargs['conversation_id']
        )

        if conversation.buyer_id == request.user.id:
            conversation.buyer_archived = False
            conversation.save(update_fields=['buyer_archived'])
        else:
            conversation.seller_archived = False
            conversation.save(update_fields=['seller_archived'])

        return Response({
            'detail': 'گفتگو با موفقیت به فهرست فعال بازگردانده شد.'
        }, status=status.HTTP_200_OK)


class MessageListCreateView(generics.ListCreateAPIView):
    serializer_class = MessageSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_conversation(self):
        return get_object_or_404(
            Conversation.objects.filter(
                buyer=self.request.user
            ) | Conversation.objects.filter(
                seller=self.request.user
            ),
            pk=self.kwargs['conversation_id']
        )

    def get_queryset(self):
        conversation = self.get_conversation()

        # علامت‌گذاری پیام‌های خوانده‌نشده طرف مقابل
        Message.objects.filter(
            conversation=conversation,
            is_read=False
        ).exclude(
            sender=self.request.user
        ).update(
            is_read=True
        )

        return Message.objects.filter(
            conversation=conversation
        ).select_related(
            'sender'
        )

    def perform_create(self, serializer):
        conversation = self.get_conversation()

        if conversation.listing.status != Listing.Status.PUBLISHED:
            raise ValidationError(
                'به دلیل غیرفعال بودن آگهی، امکان ارسال پیام جدید وجود ندارد.'
            )

        serializer.save(
            sender=self.request.user,
            conversation=conversation
        )

        conversation.save(update_fields=['updated_at'])
        recipient = (
            conversation.seller
            if self.request.user.id == conversation.buyer_id
            else conversation.buyer
        )

        Notification.objects.create(
            user=recipient,
            notification_type='new_message',
            title='پیام جدید',
            message=f'پیام جدیدی درباره آگهی «{conversation.listing.title}» دریافت کردید.',
            related_listing=conversation.listing,
            related_conversation=conversation,
        )
