from datetime import timedelta

from django.contrib import admin
from django.core.exceptions import ValidationError

from .models import Listing, ListingImage, ListingAttributeValue
from apps.notifications.models import Notification

class ListingImageInline(admin.TabularInline):
    model = ListingImage
    extra = 1


class ListingAttributeValueInline(admin.TabularInline):
    model = ListingAttributeValue
    extra = 1


@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'seller',
        'category',
        'price',
        'city',
        'status',
        'created_at',
    )

    list_filter = (
        'status',
        'transaction_type',
        'condition',
        'category',
        'province',
    )

    search_fields = (
        'title',
        'description',
        'seller__phone_number',
    )

    readonly_fields = (
        'view_count',
        'created_at',
        'updated_at',
    )

    inlines = [
        ListingImageInline,
        ListingAttributeValueInline,
    ]

    def save_model(self, request, obj, form, change):
        old_status = None

        if change:
            old_status = Listing.objects.filter(
                pk=obj.pk
            ).values_list('status', flat=True).first()

        if obj.status == Listing.Status.PUBLISHED:

            required_attributes = obj.category.attributes.filter(
                is_required=True,
                is_active=True,
            )

            missing_attributes = []

            for attribute in required_attributes:
                attribute_value = obj.attribute_values.filter(
                    attribute=attribute
                ).first()

                if not attribute_value:
                    missing_attributes.append(attribute.name)
                    continue

                value = attribute_value.value

                if value is None or value == '' or value == []:
                    missing_attributes.append(attribute.name)

            if missing_attributes:
                raise ValidationError(
                    'امکان انتشار آگهی وجود ندارد. '
                    'ویژگی‌های الزامی تکمیل نشده‌اند: '
                    + '، '.join(missing_attributes)
                )

            # فقط هنگام انتشار اولیه یا انتشار مجدد
            if old_status != Listing.Status.PUBLISHED or not obj.published_at:
                from django.utils import timezone

                obj.published_at = timezone.now()
                obj.expires_at = obj.published_at + timedelta(days=30)

        elif obj.status not in (Listing.Status.EXPIRED,):
            obj.published_at = None
            obj.expires_at = None

        super().save_model(request, obj, form, change)

        if old_status == obj.status:
            return

        if obj.status == Listing.Status.PUBLISHED:
            Notification.objects.create(
                user=obj.seller,
                notification_type='listing_published',
                title='آگهی منتشر شد',
                message=f'آگهی «{obj.title}» با موفقیت منتشر شد.',
                related_listing=obj,
            )

        elif obj.status == Listing.Status.REJECTED:
            Notification.objects.create(
                user=obj.seller,
                notification_type='listing_rejected',
                title='آگهی رد شد',
                message=(
                    f'آگهی «{obj.title}» رد شده است. '
                    f'علت: {obj.rejection_reason or "علتی ثبت نشده است."}'
                ),
                related_listing=obj,
            )


@admin.register(ListingImage)
class ListingImageAdmin(admin.ModelAdmin):
    list_display = ('listing', 'sort_order', 'created_at')
    search_fields = ('listing__title',)


@admin.register(ListingAttributeValue)
class ListingAttributeValueAdmin(admin.ModelAdmin):
    list_display = ('listing', 'attribute', 'value')
    search_fields = ('listing__title', 'attribute__name')


