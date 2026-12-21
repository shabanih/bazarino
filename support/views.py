
from django.shortcuts import get_object_or_404
from django.db.models import Prefetch
from rest_framework import generics, permissions, status
from rest_framework.response import Response

from .models import SupportTicket, SupportMessage
from .serializers import (
    SupportTicketSerializer,
    SupportMessageSerializer,
    SupportMessageCreateSerializer,
)


class SupportTicketListCreateView(generics.ListCreateAPIView):
    serializer_class = SupportTicketSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return (
            SupportTicket.objects
            .filter(user=self.request.user)
            .prefetch_related('messages__sender')
            .order_by('-updated_at')
        )

    def perform_create(self, serializer):
        ticket = serializer.save(user=self.request.user)

        # ثبت اولین پیام با متن توضیحات درخواست
        SupportMessage.objects.create(
            ticket=ticket,
            sender=self.request.user,
            message=self.request.data.get('message', '')
        )


class SupportTicketDetailView(generics.RetrieveAPIView):
    serializer_class = SupportTicketSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return (
            SupportTicket.objects
            .filter(user=self.request.user)
            .prefetch_related('messages__sender')
        )


class SupportMessageListCreateView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_ticket(self):
        return get_object_or_404(
            SupportTicket,
            pk=self.kwargs['ticket_id'],
            user=self.request.user
        )

    def get_queryset(self):
        ticket = self.get_ticket()

        return (
            SupportMessage.objects
            .filter(ticket=ticket)
            .select_related('sender')
            .order_by('created_at')
        )

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return SupportMessageCreateSerializer

        return SupportMessageSerializer

    def create(self, request, *args, **kwargs):
        ticket = self.get_ticket()

        if ticket.status == SupportTicket.Status.CLOSED:
            return Response(
                {'detail': 'این درخواست بسته شده و امکان ارسال پیام وجود ندارد.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        message = serializer.save(
            ticket=ticket,
            sender=request.user
        )

        ticket.status = SupportTicket.Status.NEW
        ticket.save(update_fields=['status', 'updated_at'])

        return Response(
            SupportMessageSerializer(
                message,
                context=self.get_serializer_context()
            ).data,
            status=status.HTTP_201_CREATED
        )


class SupportAdminReplyView(generics.CreateAPIView):
    serializer_class = SupportMessageCreateSerializer
    permission_classes = [permissions.IsAdminUser]

    def create(self, request, *args, **kwargs):
        ticket = get_object_or_404(
            SupportTicket,
            pk=kwargs['ticket_id']
        )

        if ticket.status == SupportTicket.Status.CLOSED:
            return Response(
                {'detail': 'این درخواست بسته شده است.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        message = serializer.save(
            ticket=ticket,
            sender=request.user
        )

        ticket.status = SupportTicket.Status.ANSWERED
        ticket.save(update_fields=['status', 'updated_at'])

        return Response(
            SupportMessageSerializer(
                message,
                context=self.get_serializer_context()
            ).data,
            status=status.HTTP_201_CREATED
        )
