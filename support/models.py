
from django.db import models
from django.conf import settings


class SupportTicket(models.Model):

    class Topic(models.TextChoices):
        ACCOUNT = 'account', 'ورود و حساب کاربری'
        LISTING = 'listing', 'ثبت و مدیریت آگهی'
        CHAT = 'chat', 'پیام‌ها و گفتگو'
        TECHNICAL = 'technical', 'مشکل فنی'
        PAYMENT = 'payment', 'پرداخت و هزینه‌ها'
        SUGGESTION = 'suggestion', 'پیشنهاد و انتقاد'
        OTHER = 'other', 'سایر موارد'

    class Status(models.TextChoices):
        NEW = 'new', 'جدید'
        IN_PROGRESS = 'in_progress', 'در حال بررسی'
        ANSWERED = 'answered', 'پاسخ داده شده'
        CLOSED = 'closed', 'بسته شده'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='support_tickets',
        verbose_name='کاربر'
    )

    subject = models.CharField(
        max_length=200,
        verbose_name='موضوع درخواست'
    )

    topic = models.CharField(
        max_length=20,
        choices=Topic.choices,
        default=Topic.OTHER,
        verbose_name='دسته‌بندی'
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.NEW,
        verbose_name='وضعیت'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='تاریخ ثبت'
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='آخرین بروزرسانی'
    )

    @property
    def tracking_number(self):
        if not self.pk:
            return None

        return f"NA40593{self.pk:02d}"

    class Meta:
        verbose_name = 'درخواست پشتیبانی'
        verbose_name_plural = 'درخواست‌های پشتیبانی'
        ordering = ['-updated_at']

    def __str__(self):
        return self.subject


class SupportMessage(models.Model):

    ticket = models.ForeignKey(
        SupportTicket,
        on_delete=models.CASCADE,
        related_name='messages',
        verbose_name='درخواست پشتیبانی'
    )

    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='support_messages',
        verbose_name='ارسال کننده'
    )

    message = models.TextField(
        verbose_name='متن پیام'
    )

    attachment = models.FileField(
        upload_to='support/%Y/%m/',
        blank=True,
        null=True,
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
        verbose_name = 'پیام پشتیبانی'
        verbose_name_plural = 'پیام‌های پشتیبانی'
        ordering = ['created_at']

    def __str__(self):
        return f'پیام {self.sender} - درخواست {self.ticket_id}'
