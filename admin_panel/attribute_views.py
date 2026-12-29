from django.db.models import ProtectedError
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.views.decorators.http import require_POST

from apps.categories.models import (
    Category,
    CategoryAttribute,
    CategoryAttributeOption
)

from .views import is_admin

def can_manage_category_attributes(category):
    """
    مدیریت ویژگی فقط در سطح اول و دوم مجاز است.
    """
    return (
        category.parent is None
        or category.parent.parent is None
    )

@user_passes_test(is_admin, login_url='login_admin')
def admin_category_attributes(request, category_id):

    category = get_object_or_404(
        Category,
        pk=category_id
    )
    # فقط دسته‌بندی سطح دوم مجاز به مدیریت ویژگی‌ها است
    if not category.parent or category.parent.parent:
        messages.error(
            request,
            'تعریف ویژگی فقط برای دسته‌بندی‌های سطح دوم امکان‌پذیر است.'
        )
        return redirect('admin_categories')

    # فقط دسته‌بندی سطح سوم مجاز است
    # if not category.parent or not category.parent.parent:
    #     messages.error(
    #         request,
    #         'تعریف ویژگی فقط برای دسته‌بندی‌های سطح سوم امکان‌پذیر است.'
    #     )
    #     return redirect('admin_categories')

    attributes = CategoryAttribute.objects.filter(
        category=category
    ).prefetch_related('options').order_by('sort_order', 'id')

    context = {
        'category': category,
        'attributes': attributes,
        'attribute_model': CategoryAttribute,
        'total_attributes': attributes.count(),
        'active_attributes': attributes.filter(is_active=True).count(),
        'inactive_attributes': attributes.filter(is_active=False).count(),
    }

    return render(
        request,
        'category_attributes.html',
        context
    )



@require_POST
@user_passes_test(is_admin, login_url='login_admin')
def add_category_attribute(request, category_id):

    category = get_object_or_404(
        Category,
        pk=category_id
    )
    if not category.parent or category.parent.parent:
        messages.error(
            request,
            'تعریف ویژگی فقط برای دسته‌بندی‌های سطح دوم امکان‌پذیر است.'
        )
        return redirect('admin_categories')

    name = request.POST.get('name', '').strip()
    key = request.POST.get('key', '').strip()
    field_type = request.POST.get('field_type', 'text')
    unit = request.POST.get('unit', '').strip()
    help_text = request.POST.get('help_text', '').strip()
    sort_order = request.POST.get('sort_order', '0')

    is_required = request.POST.get('is_required') == 'on'
    is_filterable = request.POST.get('is_filterable') == 'on'
    is_searchable = request.POST.get('is_searchable') == 'on'
    is_active = request.POST.get('is_active') == 'on'

    # بررسی اطلاعات ضروری
    if not name or not key:
        messages.error(
            request,
            'عنوان و شناسه ویژگی الزامی هستند.'
        )
        return redirect(
            'admin_category_attributes',
            category_id=category.id
        )

    # بررسی نوع فیلد
    valid_types = CategoryAttribute.FieldType.values

    if field_type not in valid_types:
        messages.error(
            request,
            'نوع فیلد انتخاب‌شده معتبر نیست.'
        )
        return redirect(
            'admin_category_attributes',
            category_id=category.id
        )

    # بررسی شناسه تکراری
    if CategoryAttribute.objects.filter(
        category=category,
        key=key
    ).exists():

        messages.error(
            request,
            'این شناسه قبلاً برای این دسته‌بندی ثبت شده است.'
        )
        return redirect(
            'admin_category_attributes',
            category_id=category.id
        )

    # بررسی ترتیب نمایش
    try:
        sort_order = int(sort_order)

        if sort_order < 0:
            raise ValueError

    except (ValueError, TypeError):
        messages.error(
            request,
            'ترتیب نمایش باید یک عدد صحیح و غیرمنفی باشد.'
        )
        return redirect(
            'admin_category_attributes',
            category_id=category.id
        )

    CategoryAttribute.objects.create(
        category=category,
        name=name,
        key=key,
        field_type=field_type,
        unit=unit,
        help_text=help_text,
        sort_order=sort_order,
        is_required=is_required,
        is_filterable=is_filterable,
        is_searchable=is_searchable,
        is_active=is_active
    )

    messages.success(
        request,
        'ویژگی جدید با موفقیت ثبت شد.'
    )

    return redirect(
        'admin_category_attributes',
        category_id=category.id
    )



@require_POST
@user_passes_test(is_admin, login_url='login_admin')
def edit_category_attribute(request, category_id, attribute_id):
    category = get_object_or_404(
        Category,
        pk=category_id
    )

    if not category.parent or category.parent.parent:
        messages.error(
            request,
            'ویرایش ویژگی فقط برای دسته‌بندی‌های سطح دوم امکان‌پذیر است.'
        )
        return redirect('admin_categories')

    attribute = get_object_or_404(
        CategoryAttribute,
        pk=attribute_id,
        category=category
    )


    name = request.POST.get('name', '').strip()
    key = request.POST.get('key', '').strip()
    field_type = request.POST.get('field_type', 'text')
    unit = request.POST.get('unit', '').strip()
    help_text = request.POST.get('help_text', '').strip()
    sort_order = request.POST.get('sort_order', '0')

    is_required = request.POST.get('is_required') == 'on'
    is_filterable = request.POST.get('is_filterable') == 'on'
    is_searchable = request.POST.get('is_searchable') == 'on'
    is_active = request.POST.get('is_active') == 'on'

    if not name or not key:
        messages.error(request, 'عنوان و شناسه ویژگی الزامی هستند.')
        return redirect(
            'admin_category_attributes',
            category_id=category.id
        )

    if field_type not in CategoryAttribute.FieldType.values:
        messages.error(request, 'نوع فیلد معتبر نیست.')
        return redirect(
            'admin_category_attributes',
            category_id=category.id
        )

    if CategoryAttribute.objects.filter(
        category=category,
        key=key
    ).exclude(pk=attribute.pk).exists():

        messages.error(
            request,
            'این شناسه برای ویژگی دیگری در این دسته‌بندی استفاده شده است.'
        )
        return redirect(
            'admin_category_attributes',
            category_id=category.id
        )

    try:
        sort_order = int(sort_order)

        if sort_order < 0:
            raise ValueError

    except (ValueError, TypeError):
        messages.error(
            request,
            'ترتیب نمایش باید عدد صحیح و غیرمنفی باشد.'
        )
        return redirect(
            'admin_category_attributes',
            category_id=category.id
        )

    attribute.name = name
    attribute.key = key
    attribute.field_type = field_type
    attribute.unit = unit
    attribute.help_text = help_text
    attribute.sort_order = sort_order
    attribute.is_required = is_required
    attribute.is_filterable = is_filterable
    attribute.is_searchable = is_searchable
    attribute.is_active = is_active

    attribute.save()

    messages.success(request, 'ویژگی با موفقیت ویرایش شد.')

    return redirect(
        'admin_category_attributes',
        category_id=category.id
    )


@require_POST
@user_passes_test(is_admin, login_url='login_admin')
def delete_category_attribute(request, category_id, attribute_id):

    category = get_object_or_404(Category, pk=category_id)

    if not category.parent or category.parent.parent:
        messages.error(
            request,
            'حذف ویژگی فقط برای دسته‌بندی‌های سطح دوم امکان‌پذیر است.'
        )
        return redirect('admin_categories')

    attribute = get_object_or_404(
        CategoryAttribute,
        pk=attribute_id,
        category=category
    )

    try:
        attribute.delete()

        messages.success(
            request,
            'ویژگی با موفقیت حذف شد.'
        )

    except ProtectedError:
        messages.error(
            request,
            'این ویژگی در آگهی‌های ثبت‌شده استفاده شده و امکان حذف آن وجود ندارد.'
        )

    return redirect(
        'admin_category_attributes',
        category_id=category.id
    )

@require_POST
@user_passes_test(is_admin, login_url='login_admin')
def add_category_attribute_option(request, category_id, attribute_id):

    category = get_object_or_404(Category, pk=category_id)
    if not category.parent or category.parent.parent:
        messages.error(
            request,
            'افزودن گزینه فقط برای ویژگی‌های دسته‌بندی سطح دوم امکان‌پذیر است.'
        )
        return redirect('admin_categories')

    attribute = get_object_or_404(
        CategoryAttribute,
        pk=attribute_id,
        category=category
    )

    # گزینه فقط برای ویژگی‌های انتخابی مجاز است
    if attribute.field_type not in [
        CategoryAttribute.FieldType.SELECT,
        CategoryAttribute.FieldType.MULTISELECT
    ]:
        messages.error(request, 'این نوع ویژگی امکان تعریف گزینه ندارد.')
        return redirect(
            'admin_category_attributes',
            category_id=category.id
        )

    label = request.POST.get('label', '').strip()
    value = request.POST.get('value', '').strip()
    sort_order = request.POST.get('sort_order', '0')

    if not label or not value:
        messages.error(request, 'نام و مقدار گزینه الزامی است.')

    elif CategoryAttributeOption.objects.filter(
        attribute=attribute,
        value=value
    ).exists():
        messages.error(request, 'این مقدار قبلاً برای این ویژگی ثبت شده است.')

    else:
        try:
            sort_order = int(sort_order)

            if sort_order < 0:
                raise ValueError

            CategoryAttributeOption.objects.create(
                attribute=attribute,
                label=label,
                value=value,
                sort_order=sort_order
            )

            messages.success(request, 'گزینه با موفقیت اضافه شد.')

        except ValueError:
            messages.error(request, 'ترتیب نمایش باید عددی غیرمنفی باشد.')

    return redirect(
        'admin_category_attributes',
        category_id=category.id
    )


@require_POST
@user_passes_test(is_admin, login_url='login_admin')
def delete_category_attribute_option(request, category_id, attribute_id, option_id):

    category = get_object_or_404(Category, pk=category_id)

    if not category.parent or category.parent.parent:
        messages.error(
            request,
            'تغییر وضعیت گزینه فقط برای ویژگی‌های دسته‌بندی سطح دوم امکان‌پذیر است.'
        )
        return redirect('admin_categories')

    attribute = get_object_or_404(
        CategoryAttribute,
        pk=attribute_id,
        category=category
    )

    option = get_object_or_404(
        CategoryAttributeOption,
        pk=option_id,
        attribute=attribute
    )

    option.is_active = not option.is_active
    option.save(update_fields=['is_active'])

    if option.is_active:
        messages.success(request, 'گزینه با موفقیت فعال شد.')
    else:
        messages.success(request, 'گزینه با موفقیت غیرفعال شد.')

    return redirect(
        'admin_category_attributes',
        category_id=category.id
    )


