from django.contrib import messages
from django.db.models import ProtectedError
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import user_passes_test
from django.views.decorators.http import require_POST

from apps.categories.models import Category
from .views import is_admin


@user_passes_test(is_admin, login_url='login_admin')
def admin_categories(request):
    all_categories = Category.objects.all()

    categories = Category.objects.filter(
        parent__isnull=True
    ).prefetch_related(
        'children__children'
    ).order_by(
        'sort_order', 'name'
    )

    context = {
        'categories': categories,
        'total_categories': all_categories.count(),

        'active_categories': all_categories.filter(
            is_active=True
        ).count(),

        'inactive_categories': all_categories.filter(
            is_active=False
        ).count(),
        'all_categories': all_categories.order_by(
            'sort_order', 'name'
        ),
    }

    return render(
        request,
        'categories.html',
        context
    )


@user_passes_test(is_admin, login_url='login_admin')
def add_category(request):

    if request.method == 'POST':

        name = request.POST.get('name', '').strip()
        slug = request.POST.get('slug', '').strip()
        parent_id = request.POST.get('parent')
        description = request.POST.get('description', '').strip()
        icon = request.POST.get('icon', '').strip()
        sort_order = request.POST.get('sort_order') or 0

        parent = None

        if parent_id:
            parent = get_object_or_404(
                Category,
                pk=parent_id
            )

            if parent.parent and parent.parent.parent:
                messages.error(
                    request,
                    'حداکثر عمق دسته‌بندی سه سطح است.'
                )
                return redirect('admin_categories')

        if not name or not slug:
            messages.error(
                request,
                'نام و شناسه URL دسته‌بندی الزامی هستند.'
            )
            return redirect('admin_categories')

        if Category.objects.filter(slug=slug).exists():
            messages.error(
                request,
                'این شناسه URL قبلاً استفاده شده است.'
            )
            return redirect('admin_categories')

        Category.objects.create(
            name=name,
            slug=slug,
            parent=parent,
            description=description,
            icon=icon,
            sort_order=sort_order
        )

        messages.success(
            request,
            'دسته‌بندی با موفقیت ایجاد شد.'
        )

        return redirect('admin_categories')

    return redirect('admin_categories')


@user_passes_test(is_admin, login_url='login_admin')
def edit_category(request, category_id):

    category = get_object_or_404(
        Category,
        pk=category_id
    )

    if request.method == 'POST':

        name = request.POST.get('name', '').strip()
        slug = request.POST.get('slug', '').strip()
        parent_id = request.POST.get('parent')
        description = request.POST.get('description', '').strip()
        icon = request.POST.get('icon', '').strip()
        sort_order = request.POST.get('sort_order') or 0

        parent = None

        if parent_id:
            parent = get_object_or_404(
                Category,
                pk=parent_id
            )

            # جمع‌آوری تمام زیرمجموعه‌ها
            descendant_ids = set()
            pending_categories = list(category.children.all())

            while pending_categories:
                current = pending_categories.pop()

                if current.id in descendant_ids:
                    continue

                descendant_ids.add(current.id)
                pending_categories.extend(current.children.all())

            # جلوگیری از انتخاب خود دسته یا زیرمجموعه‌های آن
            if parent.id == category.id or parent.id in descendant_ids:
                messages.error(
                    request,
                    'نمی‌توان خود دسته‌بندی یا زیرمجموعه‌های آن را به‌عنوان والد انتخاب کرد.'
                )
                return redirect('admin_categories')
            # محاسبه عمق والد انتخاب‌شده
            parent_depth = 0
            current_parent = parent

            while current_parent:
                parent_depth += 1
                current_parent = current_parent.parent

            # محاسبه بیشترین عمق زیرشاخه‌های دسته‌بندی فعلی
            subtree_height = 0
            pending_categories = [
                (child, 1) for child in category.children.all()
            ]

            while pending_categories:
                current, depth = pending_categories.pop()

                subtree_height = max(subtree_height, depth)

                for child in current.children.all():
                    pending_categories.append((child, depth + 1))

            # بررسی عمق نهایی پس از جابه‌جایی
            new_max_depth = parent_depth + 1 + subtree_height

            if new_max_depth > 3:
                messages.error(
                    request,
                    'با این تغییر، عمق دسته‌بندی بیشتر از سه سطح خواهد شد.'
                )
                return redirect('admin_categories')

            # if parent.parent and parent.parent.parent:
            #     messages.error(
            #         request,
            #         'حداکثر عمق دسته‌بندی سه سطح است.'
            #     )
            #     return redirect('admin_categories')

        if not name or not slug:
            messages.error(
                request,
                'نام و شناسه URL الزامی هستند.'
            )
            return redirect('admin_categories')

        if Category.objects.filter(
            slug=slug
        ).exclude(pk=category.pk).exists():
            messages.error(
                request,
                'این شناسه URL قبلاً استفاده شده است.'
            )
            return redirect('admin_categories')

        category.name = name
        category.slug = slug
        category.parent = parent
        category.description = description
        category.icon = icon
        category.sort_order = sort_order

        category.save()

        messages.success(
            request,
            'دسته‌بندی با موفقیت ویرایش شد.'
        )

        return redirect('admin_categories')

    return redirect('admin_categories')


@require_POST
@user_passes_test(is_admin, login_url='login_admin')
def toggle_category_status(request, category_id):

    category = get_object_or_404(
        Category,
        pk=category_id
    )

    category.is_active = not category.is_active
    category.save(update_fields=['is_active'])

    if category.is_active:
        messages.success(
            request,
            'دسته‌بندی با موفقیت فعال شد.'
        )
    else:
        messages.success(
            request,
            'دسته‌بندی با موفقیت غیرفعال شد.'
        )

    return redirect('admin_categories')


@require_POST
@user_passes_test(is_admin, login_url='login_admin')
def delete_category(request, category_id):

    category = get_object_or_404(Category, pk=category_id)

    # بررسی وجود زیرمجموعه
    if category.children.exists():
        messages.error(
            request,
            'این دسته‌بندی دارای زیرمجموعه است و قابل حذف نیست.'
        )
        return redirect('admin_categories')

    # بررسی وجود ویژگی
    if category.attributes.exists():
        messages.error(
            request,
            'برای این دسته‌بندی ویژگی تعریف شده است و قابل حذف نیست.'
        )
        return redirect('admin_categories')

    try:
        category.delete()

        messages.success(
            request,
            'دسته‌بندی با موفقیت حذف شد.'
        )

    except ProtectedError:
        messages.error(
            request,
            'این دسته‌بندی به اطلاعات دیگری متصل است و قابل حذف نیست.'
        )

    return redirect('admin_categories')