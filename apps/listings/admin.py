
from django.contrib import admin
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


@admin.register(ListingImage)
class ListingImageAdmin(admin.ModelAdmin):
    list_display = ('listing', 'sort_order', 'created_at')
    search_fields = ('listing__title',)


@admin.register(ListingAttributeValue)
class ListingAttributeValueAdmin(admin.ModelAdmin):
    list_display = ('listing', 'attribute', 'value')
    search_fields = ('listing__title', 'attribute__name')
