
from django.contrib import admin
from .models import (
    Category,
    CategoryAttribute,
    CategoryAttributeOption
)


class CategoryAttributeInline(admin.TabularInline):
    model = CategoryAttribute
    extra = 1


class CategoryAttributeOptionInline(admin.TabularInline):
    model = CategoryAttributeOption
    extra = 1


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'parent',
        'is_active',
        'sort_order',
    )

    list_filter = ('is_active',)
    search_fields = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}
    inlines = [CategoryAttributeInline]


@admin.register(CategoryAttribute)
class CategoryAttributeAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'category',
        'field_type',
        'is_required',
        'is_filterable',
        'is_active',
    )

    list_filter = (
        'category',
        'field_type',
        'is_required',
        'is_active',
    )

    search_fields = ('name', 'key', 'category__name')
    inlines = [CategoryAttributeOptionInline]


@admin.register(CategoryAttributeOption)
class CategoryAttributeOptionAdmin(admin.ModelAdmin):
    list_display = (
        'label',
        'value',
        'attribute',
        'sort_order',
    )

    search_fields = ('label', 'value', 'attribute__name')
