
from django.contrib import admin

from .models import (
    Category,
    CategoryAttribute,
    CategoryAttributeOption,
)


class CategoryAttributeInline(admin.TabularInline):
    model = CategoryAttribute
    extra = 0
    show_change_link = True
    fields = (
        'name',
        'key',
        'field_type',
        'is_required',
        'is_filterable',
        'is_searchable',
        'is_active',
        'sort_order',
    )


class CategoryAttributeOptionInline(admin.TabularInline):
    model = CategoryAttributeOption
    extra = 0
    fields = ('label', 'value', 'sort_order')


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'parent',
        'is_active',
        'sort_order',
        'created_at',
    )

    list_filter = (
        'is_active',
        'parent',
    )

    search_fields = (
        'name',
        'slug',
        'description',
    )

    prepopulated_fields = {
        'slug': ('name',)
    }

    list_editable = (
        'is_active',
        'sort_order',
    )

    list_select_related = ('parent',)
    ordering = ('sort_order', 'name')
    inlines = [CategoryAttributeInline]


@admin.register(CategoryAttribute)
class CategoryAttributeAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'category',
        'field_type',
        'is_required',
        'is_filterable',
        'is_searchable',
        'is_active',
        'sort_order',
    )

    list_filter = (
        'category',
        'field_type',
        'is_required',
        'is_filterable',
        'is_searchable',
        'is_active',
    )

    search_fields = (
        'name',
        'key',
        'category__name',
    )

    list_editable = (
        'is_required',
        'is_filterable',
        'is_searchable',
        'is_active',
        'sort_order',
    )

    list_select_related = ('category',)
    ordering = ('category', 'sort_order', 'id')
    inlines = [CategoryAttributeOptionInline]


@admin.register(CategoryAttributeOption)
class CategoryAttributeOptionAdmin(admin.ModelAdmin):
    list_display = (
        'label',
        'value',
        'attribute',
        'sort_order',
    )

    list_filter = (
        'attribute__category',
    )

    search_fields = (
        'label',
        'value',
        'attribute__name',
    )

    list_editable = ('sort_order',)
    list_select_related = ('attribute', 'attribute__category')
    ordering = ('attribute', 'sort_order', 'id')
