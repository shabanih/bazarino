
from django.conf import settings
from django.db import models


class Notification(models.Model):

    NOTIFICATION_TYPES = [
        ('new_message', 'پیام جدید'),
        ('listing_approved', 'تأیید آگهی'),
        ('listing_rejected', 'رد آگهی'),
        ('listing_published', 'انتشار آگهی'),
        ('listing_expired', 'پایان اعتبار آگهی'),
        ('account', 'حساب کاربری'),
        ('system', 'اعلان سیستمی'),
        ('support_reply', 'پاسخ پشتیبانی'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications',
        verbose_name='کاربر'
    )

    notification_type = models.CharField(
        max_length=30,
        choices=NOTIFICATION_TYPES,
        verbose_name='نوع اعلان'
    )

    title = models.CharField(
        max_length=200,
        verbose_name='عنوان'
    )

    message = models.TextField(
        verbose_name='متن اعلان'
    )

    related_listing = models.ForeignKey(
        'listings.Listing',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='notifications',
        verbose_name='آگهی مرتبط'
    )

    related_conversation = models.ForeignKey(
        'chat.Conversation',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='notifications',
        verbose_name='گفتگوی مرتبط'
    )

    is_read = models.BooleanField(
        default=False,
        verbose_name='خوانده شده'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='تاریخ ایجاد'
    )

    class Meta:
        verbose_name = 'اعلان'
        verbose_name_plural = 'اعلان‌ها'
        ordering = ['-created_at']

        indexes = [
            models.Index(
                fields=['user', 'is_read', '-created_at'],
                name='notif_user_read_date_idx'
            ),
        ]

    def __str__(self):
        return f'{self.user.phone_number} - {self.title}'
