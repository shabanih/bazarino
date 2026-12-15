
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class Report(models.Model):

    REASON_CHOICES = [
        ('fraud', 'کلاهبرداری'),
        ('fake', 'اطلاعات یا آگهی جعلی'),
        ('prohibited', 'کالای غیرمجاز'),
        ('wrong_category', 'دسته‌بندی اشتباه'),
        ('duplicate', 'آگهی تکراری'),
        ('inappropriate', 'محتوای نامناسب'),
        ('expired_product', 'کالای تاریخ‌گذشته'),
        ('other', 'سایر موارد'),
    ]

    STATUS_CHOICES = [
        ('pending', 'در انتظار بررسی'),
        ('reviewing', 'در حال بررسی'),
        ('resolved', 'رسیدگی شده'),
        ('rejected', 'رد گزارش'),
    ]

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='submitted_reports',
        verbose_name='گزارش‌دهنده'
    )

    reported_listing = models.ForeignKey(
        'listings.Listing',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='reports',
        verbose_name='آگهی گزارش‌شده'
    )

    reported_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='received_reports',
        verbose_name='کاربر گزارش‌شده'
    )

    reason = models.CharField(
        max_length=30,
        choices=REASON_CHOICES,
        verbose_name='دلیل گزارش'
    )

    description = models.TextField(
        blank=True,
        verbose_name='توضیحات تکمیلی'
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name='وضعیت بررسی'
    )

    admin_note = models.TextField(
        blank=True,
        verbose_name='یادداشت مدیر'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='تاریخ ثبت'
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='آخرین بروزرسانی'
    )

    class Meta:
        verbose_name = 'گزارش تخلف'
        verbose_name_plural = 'گزارش‌های تخلف'
        ordering = ['-created_at']

        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(reported_listing__isnull=False, reported_user__isnull=True)
                    | Q(reported_listing__isnull=True, reported_user__isnull=False)
                ),
                name='report_exactly_one_target'
            )
        ]

        indexes = [
            models.Index(
                fields=['status', '-created_at'],
                name='report_status_date_idx'
            )
        ]

    def clean(self):
        if self.reporter_id and self.reported_user_id:
            if self.reporter_id == self.reported_user_id:
                raise ValidationError(
                    'نمی‌توانید خودتان را گزارش کنید.'
                )

        if self.reporter_id and self.reported_listing_id:
            if self.reported_listing.seller_id == self.reporter_id:
                raise ValidationError(
                    'نمی‌توانید آگهی خودتان را گزارش کنید.'
                )

    def __str__(self):
        return f'گزارش #{self.pk} - {self.get_reason_display()}'
