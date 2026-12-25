
from django.conf import settings
from django.db import models


class Favorite(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='favorites',
        verbose_name='کاربر'
    )

    listing = models.ForeignKey(
        'listings.Listing',
        on_delete=models.CASCADE,
        related_name='favorited_by',
        verbose_name='آگهی'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='تاریخ افزودن'
    )

    class Meta:
        verbose_name = 'علاقه‌مندی'
        verbose_name_plural = 'علاقه‌مندی‌ها'
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'listing'],
                name='unique_user_favorite_listing'
            )
        ]

    def __str__(self):
        return f'{self.user.phone_number} - {self.listing.title}'


class ListingNote(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='listing_notes',
        verbose_name='کاربر'
    )

    listing = models.ForeignKey(
        'listings.Listing',
        on_delete=models.CASCADE,
        related_name='personal_notes',
        verbose_name='آگهی'
    )

    content = models.TextField(
        verbose_name='متن یادداشت'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='تاریخ ایجاد'
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='آخرین ویرایش'
    )

    class Meta:
        verbose_name = 'یادداشت آگهی'
        verbose_name_plural = 'یادداشت‌های آگهی'
        ordering = ['-updated_at']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'listing'],
                name='unique_user_listing_note'
            )
        ]

    def __str__(self):
        return f'{self.user} - {self.listing.title}'