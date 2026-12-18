
from django.contrib import admin
from django.core.exceptions import ValidationError

from .models import Listing, ListingImage, ListingAttributeValue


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

            if not obj.published_at:
                from django.utils import timezone
                obj.published_at = timezone.now()

        else:
            obj.published_at = None

        super().save_model(request, obj, form, change)


@admin.register(ListingImage)
class ListingImageAdmin(admin.ModelAdmin):
    list_display = ('listing', 'sort_order', 'created_at')
    search_fields = ('listing__title',)


@admin.register(ListingAttributeValue)
class ListingAttributeValueAdmin(admin.ModelAdmin):
    list_display = ('listing', 'attribute', 'value')
    search_fields = ('listing__title', 'attribute__name')


