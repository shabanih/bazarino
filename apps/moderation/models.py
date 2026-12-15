
from django.conf import settings
from django.db import models


class ModerationLog(models.Model):

    ACTION_CHOICES = [
        ('approved', 'تأیید آگهی'),
        ('rejected', 'رد آگهی'),
        ('suspended', 'تعلیق آگهی'),
        ('restored', 'بازگردانی آگهی'),
    ]

    listing = models.ForeignKey(
        'listings.Listing',
        on_delete=models.CASCADE,
        related_name='moderation_logs',
        verbose_name='آگهی'
    )

    moderator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='moderation_actions',
        verbose_name='مدیر بررسی‌کننده'
    )

    action = models.CharField(
        max_length=20,
        choices=ACTION_CHOICES,
        verbose_name='اقدام انجام‌شده'
    )

    note = models.TextField(
        blank=True,
        verbose_name='توضیحات مدیر'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='تاریخ بررسی'
    )

    class Meta:
        verbose_name = 'سابقه بررسی آگهی'
        verbose_name_plural = 'سوابق بررسی آگهی‌ها'
        ordering = ['-created_at']

        indexes = [
            models.Index(
                fields=['listing', '-created_at'],
                name='mod_listing_date_idx'
            )
        ]

    def __str__(self):
        return f'{self.listing.title} - {self.get_action_display()}'
