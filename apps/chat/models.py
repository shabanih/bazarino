
from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.db import models
from django.db.models import Q
from rest_framework.exceptions import ValidationError


class Conversation(models.Model):

    listing = models.ForeignKey(
        'listings.Listing',
        on_delete=models.CASCADE,
        related_name='conversations',
        verbose_name='آگهی'
    )

    buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='buyer_conversations',
        verbose_name='خریدار'
    )

    seller = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='seller_conversations',
        verbose_name='فروشنده'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='تاریخ ایجاد'
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='آخرین بروزرسانی'
    )
    buyer_archived = models.BooleanField(
        default=False,
        verbose_name='آرشیو توسط خریدار'
    )

    seller_archived = models.BooleanField(
        default=False,
        verbose_name='آرشیو توسط فروشنده'
    )

    class Meta:
        verbose_name = 'گفتگو'
        verbose_name_plural = 'گفتگوها'
        ordering = ['-updated_at']

        constraints = [
            models.UniqueConstraint(
                fields=['listing', 'buyer'],
                name='unique_listing_buyer_conversation'
            ),
            models.CheckConstraint(
                condition=~Q(buyer=models.F('seller')),
                name='conversation_buyer_not_seller'
            )
        ]

    def __str__(self):
        return f'{self.listing.title} - {self.buyer.phone_number}'


def validate_chat_file_size(file):
    max_size = 10 * 1024 * 1024  # 10 MB

    if file.size > max_size:
        raise ValidationError('حجم فایل نباید بیشتر از ۱۰ مگابایت باشد.')



class Message(models.Model):

    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name='messages',
        verbose_name='گفتگو'
    )

    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_messages',
        verbose_name='فرستنده'
    )

    body = models.TextField(
        blank=True,
        verbose_name='متن پیام'
    )
    file = models.FileField(
        upload_to='chat/%Y/%m/%d/',
        blank=True,
        null=True,
        validators=[
            FileExtensionValidator(
                allowed_extensions=[
                    'jpg', 'jpeg', 'png', 'webp',
                    'pdf',
                    'doc', 'docx',
                    'xls', 'xlsx',
                    'txt'
                ]
            ),
            validate_chat_file_size,
        ],
        verbose_name='فایل پیوست'
    )

    is_read = models.BooleanField(
        default=False,
        verbose_name='خوانده شده'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='تاریخ ارسال'
    )

    class Meta:
        verbose_name = 'پیام'
        verbose_name_plural = 'پیام‌ها'
        ordering = ['created_at']

        indexes = [
            models.Index(
                fields=['conversation', 'created_at'],
                name='chat_conv_created_idx'
            ),
            models.Index(
                fields=['conversation', 'is_read'],
                name='chat_conv_read_idx'
            )
        ]

    def __str__(self):
        return f'{self.sender.phone_number}: {self.body[:40]}'

    def clean(self):
        super().clean()

        if not self.body.strip() and not self.file:
            raise ValidationError('متن پیام یا فایل پیوست باید وارد شود.')

        if self.sender_id and self.conversation_id:
            participants = [
                self.conversation.buyer_id,
                self.conversation.seller_id
            ]

            if self.sender_id not in participants:
                raise ValidationError(
                    'فرستنده پیام باید خریدار یا فروشنده این گفتگو باشد.'
                )

