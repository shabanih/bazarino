import calendar

from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import user_passes_test
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse

import sweetify
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.models import User
from apps.listings.models import Listing, ListingAdminLog, ListingStatusHistory
from support.models import SupportTicket


def is_admin(user):
    return user.is_authenticated and user.is_superuser


@user_passes_test(is_admin, login_url='admin_panel:login')
def admin_dashboard(request):

    context = {
        # کاربران
        'total_users': User.objects.count(),

        # آگهی‌ها
        'total_listings': Listing.objects.count(),
        'pending_listings': Listing.objects.filter(
            status=Listing.Status.PENDING
        ).count(),

        # تیکت‌های پشتیبانی باز
        'open_tickets': SupportTicket.objects.filter(
            status__in=[
                SupportTicket.Status.NEW,
                SupportTicket.Status.IN_PROGRESS
            ]
        ).count(),
    }

    return render(
        request,
        'dashboard.html',
        context
    )



@user_passes_test(is_admin, login_url='admin_panel:login')
def admin_listings(request):

    # تمام آگهی‌ها
    all_listings = Listing.objects.all()

    # فیلترهای جستجو
    listings = Listing.objects.select_related(
        'seller',
        'category',
        'province',
        'city',
    ).prefetch_related(
        'images'
    )

    search = request.GET.get('search', '').strip()
    status = request.GET.get('status', '').strip()
    category_id = request.GET.get('category', '').strip()

    # جستجو
    if search:
        listings = listings.filter(
            Q(title__icontains=search) |
            Q(seller__phone_number__icontains=search) |
            Q(seller__first_name__icontains=search) |
            Q(seller__last_name__icontains=search)
        )

    # فیلتر وضعیت
    valid_statuses = [
        value for value, label in Listing.Status.choices
    ]

    if status in valid_statuses:
        listings = listings.filter(status=status)

    # فیلتر دسته‌بندی
    if category_id.isdigit():
        listings = listings.filter(category_id=int(category_id))

    sort = request.GET.get('sort', 'newest')

    sort_options = {
        'newest': '-created_at',
        'oldest': 'created_at',
        'most_viewed': '-view_count',
        'least_viewed': 'view_count',
    }

    listings = listings.order_by(
        sort_options.get(sort, '-created_at')
    )

    listings = listings.distinct()



    # صفحه‌بندی؛ هر صفحه ۲۰ آگهی
    paginator = Paginator(listings, 40)

    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'listings': page_obj,
        'page_obj': page_obj,
        # آمار کلی، مستقل از فیلترها
        'total_listings': all_listings.count(),

        'pending_count': all_listings.filter(
            status=Listing.Status.PENDING
        ).count(),

        'published_count': all_listings.filter(
            status=Listing.Status.PUBLISHED
        ).count(),

        'rejected_count': all_listings.filter(
            status=Listing.Status.REJECTED
        ).count(),

        'unpublished_count': all_listings.filter(
            status=Listing.Status.UNPUBLISHED
        ).count(),

        'expired_count': all_listings.filter(
            status=Listing.Status.EXPIRED
        ).count(),

        'archived_count': all_listings.filter(
            status=Listing.Status.ARCHIVED
        ).count(),

        # مقادیر فیلترها
        'search': search,
        'selected_status': status,
        'selected_category': category_id,

        # دسته‌بندی‌های موجود در آگهی‌ها
        'categories': all_listings.values_list(
            'category_id',
            'category__name'
        ).distinct().order_by('category__name'),
        'status_choices': Listing.Status.choices,
        'sort': sort,
    }

    return render(
        request,
        'listings.html',
        context
    )


def admin_login_view(request):

    if request.method == 'POST':

        mobile = request.POST.get('mobile', '').strip()
        password = request.POST.get('password1', '')

        user = authenticate(
            request,
            phone_number=mobile,
            password=password
        )

        if user is not None and user.is_superuser:

            login(request, user)

            return redirect('dashboard')

        messages.error(
            request,
            'شماره موبایل یا رمز عبور اشتباه است!'
        )

    return render(request, 'login.html')


def logout_admin(request):

    if request.method == 'POST':
        logout(request)

    return redirect('login_admin')


@user_passes_test(is_admin, login_url='login_admin')
def admin_users(request):

    search = request.GET.get('search', '').strip()

    users = User.objects.all().order_by('-date_joined')

    if search:
        users = users.filter(
            Q(phone_number__icontains=search) |
            Q(first_name__icontains=search) |
            Q(last_name__icontains=search)
        )

    paginator = Paginator(users, 15)

    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'search': search,
        'total_users': users.count(),
    }

    return render(
        request,
        'users.html',
        context
    )


@user_passes_test(is_admin, login_url='login_admin')
def admin_user_detail(request, user_id):

    user = get_object_or_404(User, pk=user_id)

    listings = user.listings.select_related(
        'category',
        'city'
    ).order_by('-created_at')

    paginator = Paginator(listings, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        'profile_user': user,
        'page_obj': page_obj,
        'total_listings': listings.count(),
    }

    return render(
        request,
        'user_detail.html',
        context
    )

@require_POST
@user_passes_test(is_admin, login_url='login_admin')
def toggle_user_status(request, user_id):

    target_user = get_object_or_404(User, pk=user_id)

    # جلوگیری از غیرفعال کردن حساب خود مدیر
    if target_user.pk == request.user.pk:
        messages.error(
            request,
            'امکان غیرفعال کردن حساب خودتان وجود ندارد.'
        )
        return redirect('user_detail', user_id=user_id)

    target_user.is_active = not target_user.is_active

    target_user.save(update_fields=['is_active'])

    if target_user.is_active:
        messages.success(request, 'حساب کاربر با موفقیت فعال شد.')
    else:
        messages.success(request, 'حساب کاربر با موفقیت غیرفعال شد.')

    return redirect('user_detail', user_id=user_id)


@user_passes_test(is_admin, login_url='login_admin')
def admin_listing_detail(request, listing_id):


    listing = get_object_or_404(
        Listing.objects.select_related(
            'seller',
            'category',
            'province',
            'city',
            'neighborhood'
        ).prefetch_related(
            'images',
            'attribute_values__attribute__options'
        ),
        pk=listing_id
    )
    admin_logs = listing.admin_logs.select_related(
        'admin'
    ).all()

    status_histories = listing.status_histories.select_related(
        'changed_by'
    ).all()

    # آخرین سابقه ویرایش آگهی
    edit_history = listing.edit_histories.first()
    edit_histories = listing.edit_histories.select_related(
        'edited_by'
    ).all()

    is_edited_listing = (
            listing.status == Listing.Status.PENDING
            and edit_history is not None
    )
    changed_fields = {}

    if edit_history:
        previous = edit_history.previous_data

        changed_fields = {
            'title': previous.get('title') != listing.title,

            'description': previous.get('description') != listing.description,

            'category': previous.get('category_id') != listing.category_id,

            'transaction_type': previous.get('transaction_type') != listing.transaction_type,

            'price': str(previous.get('price')) != (
                str(listing.price) if listing.price is not None else None
            ),

            'condition': previous.get('condition') != listing.condition,

            'province': previous.get('province_id') != listing.province_id,

            'city': previous.get('city_id') != listing.city_id,

            'neighborhood': previous.get('neighborhood_id') != listing.neighborhood_id,

            'contact_method': previous.get('contact_method') != listing.contact_method,
        }

    # ویژگی‌های اختصاصی قبلی و فعلی
    previous_attributes = {
        item['attribute_id']: item
        for item in (
            edit_history.previous_data.get('attributes', [])
            if edit_history else []
        )
    }

    current_attributes = {
        item.attribute_id: item
        for item in listing.attribute_values.select_related(
            'attribute'
        ).prefetch_related(
            'attribute__options'
        )
    }

    changed_attributes = []

    for attribute_id in set(previous_attributes) | set(current_attributes):

        old_item = previous_attributes.get(attribute_id)
        new_item = current_attributes.get(attribute_id)

        old_value = old_item['value'] if old_item else None
        new_value = new_item.value if new_item else None

        if old_item is None or new_item is None or old_value != new_value:

            # مقدار فارسی قبلی
            old_display_value = old_value

            if old_item and new_item:

                attribute = new_item.attribute

                if attribute.field_type == 'select':

                    option = attribute.options.filter(
                        value=str(old_value)
                    ).first()

                    if option:
                        old_display_value = option.label

                elif attribute.field_type == 'multiselect':

                    if isinstance(old_value, list):

                        labels = []

                        for selected_value in old_value:
                            option = attribute.options.filter(
                                value=str(selected_value)
                            ).first()

                            labels.append(
                                option.label if option else str(selected_value)
                            )

                        old_display_value = '، '.join(labels)

                elif attribute.field_type == 'boolean':

                    if old_value is True or str(old_value).lower() in ['true', '1']:
                        old_display_value = 'بله'

                    elif old_value is False or str(old_value).lower() in ['false', '0']:
                        old_display_value = 'خیر'

            # مقدار فارسی جدید
            new_display_value = new_value

            if new_item:

                attribute = new_item.attribute

                if attribute.field_type == 'select':

                    option = attribute.options.filter(
                        value=str(new_value)
                    ).first()

                    if option:
                        new_display_value = option.label

                elif attribute.field_type == 'multiselect':

                    if isinstance(new_value, list):

                        labels = []

                        for selected_value in new_value:
                            option = attribute.options.filter(
                                value=str(selected_value)
                            ).first()

                            labels.append(
                                option.label if option else str(selected_value)
                            )

                        new_display_value = '، '.join(labels)

                elif attribute.field_type == 'boolean':

                    if new_value is True or str(new_value).lower() in ['true', '1']:
                        new_display_value = 'بله'

                    elif new_value is False or str(new_value).lower() in ['false', '0']:
                        new_display_value = 'خیر'

            changed_attributes.append({
                'name': (
                    new_item.attribute.name
                    if new_item else old_item['attribute_name']
                ),
                'old_value': old_value,
                'new_value': new_value,
                'old_display_value': old_display_value,
                'new_display_value': new_display_value,
                'change_type': (
                    'added' if old_item is None
                    else 'removed' if new_item is None
                    else 'modified'
                )
            })

    # تصاویر قبلی
    previous_images = (
        edit_history.previous_data.get('images', [])
        if edit_history else []
    )

    # تصاویر فعلی
    current_images = list(listing.images.all())

    previous_image_ids = {
        image['id'] for image in previous_images
    }

    current_image_ids = {
        image.id for image in current_images
    }

    removed_images = [
        image for image in previous_images
        if image['id'] not in current_image_ids
    ]

    added_images = [
        image for image in current_images
        if image.id not in previous_image_ids
    ]

    # آماده‌سازی ویژگی‌های فعلی با مقادیر فارسی
    attributes = []

    for item in listing.attribute_values.select_related(
            'attribute'
    ).prefetch_related(
        'attribute__options'
    ):

        attribute = item.attribute
        value = item.value
        display_value = value

        if attribute.field_type == 'select':

            option = attribute.options.filter(
                value=str(value)
            ).first()

            if option:
                display_value = option.label

        elif attribute.field_type == 'multiselect':

            if isinstance(value, list):

                labels = []

                for selected_value in value:
                    option = attribute.options.filter(
                        value=str(selected_value)
                    ).first()

                    labels.append(
                        option.label if option else str(selected_value)
                    )

                display_value = '، '.join(labels)

        elif attribute.field_type == 'boolean':

            if value is True or str(value).lower() in ['true', '1']:
                display_value = 'بله'

            elif value is False or str(value).lower() in ['false', '0']:
                display_value = 'خیر'

        attributes.append({
            'attribute': attribute,
            'value': value,
            'display_value': display_value,
        })
    context = {
        'listing': listing,
        'attributes': attributes,
        'edit_history': edit_history,
        'previous_data': (
            edit_history.previous_data
            if edit_history else None
        ),
        'is_edited_listing': is_edited_listing,
        'changed_fields': changed_fields,
        'changed_attributes': changed_attributes,
        'removed_images': removed_images,
        'added_images': added_images,
        'edit_histories': edit_histories,
        'admin_logs': admin_logs,
        'status_histories': status_histories,
    }

    return render(
        request,
        'admin_listing_detail.html',
        context
    )



@require_POST
@user_passes_test(is_admin, login_url='login_admin')
def publish_listing(request, listing_id):
    listing = get_object_or_404(Listing, pk=listing_id)

    if listing.status != Listing.Status.PENDING:
        messages.error(
            request,
            'فقط آگهی‌های در انتظار تأیید قابل انتشار هستند.'
        )
        return redirect(
            'admin_listing_detail',
            listing_id=listing_id
        )

    now = timezone.now()

    # اگر قبلاً منتشر نشده، تاریخ انتشار جدید ثبت شود
    if listing.status != Listing.Status.PUBLISHED:
        listing.published_at = now
        listing.expires_at = now + timezone.timedelta(days=30)

    old_status = listing.status

    listing.status = Listing.Status.PUBLISHED
    listing.rejection_reason = ''
    listing.unpublish_reason = ''

    listing.save(update_fields=[
        'status',
        'published_at',
        'expires_at',
        'rejection_reason',
        'unpublish_reason',
        'updated_at'
    ])
    if old_status != listing.status:
        ListingStatusHistory.objects.create(
            listing=listing,
            changed_by=request.user,
            old_status=old_status,
            new_status=listing.status,
            description='تغییر وضعیت به دلیل انتشار آگهی توسط مدیر'
        )
    if old_status != listing.status:
        ListingAdminLog.objects.create(
            listing=listing,
            admin=request.user,
            action=ListingAdminLog.Action.PUBLISHED,
            reason=''
        )

    messages.success(request, 'آگهی با موفقیت تأیید و منتشر شد.')

    return redirect('admin_listing_detail', listing_id=listing_id)


@require_POST
@user_passes_test(is_admin, login_url='login_admin')
def reject_listing(request, listing_id):

    listing = get_object_or_404(Listing, pk=listing_id)

    # فقط آگهی‌های در انتظار تأیید قابل رد شدن هستند
    if listing.status != Listing.Status.PENDING:
        messages.error(
            request,
            'فقط آگهی‌های در انتظار تأیید قابل رد شدن هستند.'
        )
        return redirect(
            'admin_listing_detail',
            listing_id=listing_id
        )

    rejection_reason = request.POST.get(
        'rejection_reason', ''
    ).strip()

    if not rejection_reason:
        messages.error(
            request,
            'لطفاً دلیل عدم تأیید آگهی را وارد کنید.'
        )
        return redirect(
            'admin_listing_detail',
            listing_id=listing_id
        )
    old_status = listing.status
    listing.status = Listing.Status.REJECTED
    listing.rejection_reason = rejection_reason

    listing.save(update_fields=[
        'status',
        'rejection_reason',
        'updated_at'
    ])
    if old_status != listing.status:
        ListingStatusHistory.objects.create(
            listing=listing,
            changed_by=request.user,
            old_status=old_status,
            new_status=listing.status,
            description=f'رد آگهی توسط مدیر: {rejection_reason}'
        )
    ListingAdminLog.objects.create(
        listing=listing,
        admin=request.user,
        action=ListingAdminLog.Action.REJECTED,
        reason=rejection_reason
    )

    messages.success(request, 'آگهی با موفقیت رد شد.')

    return redirect(
        'admin_listing_detail',
        listing_id=listing_id
    )



@require_POST
@user_passes_test(is_admin, login_url='login_admin')
def unpublish_listing(request, listing_id):

    listing = get_object_or_404(
        Listing,
        pk=listing_id
    )

    # فقط آگهی منتشرشده قابل لغو انتشار است
    if listing.status != Listing.Status.PUBLISHED:
        messages.error(
            request,
            'فقط آگهی‌های منتشرشده قابل لغو انتشار هستند.'
        )
        return redirect(
            'admin_listing_detail',
            listing_id=listing_id
        )

    reason = request.POST.get(
        'unpublish_reason',
        ''
    ).strip()

    if not reason:
        messages.error(
            request,
            'لطفاً دلیل لغو انتشار را وارد کنید.'
        )
        return redirect(
            'admin_listing_detail',
            listing_id=listing_id
        )
    old_status = listing.status
    listing.status = Listing.Status.UNPUBLISHED

    # دلیل لغو انتشار را فعلاً در rejection_reason ذخیره می‌کنیم
    listing.unpublish_reason = reason

    listing.save(update_fields=[
        'status',
        'unpublish_reason',
        'updated_at'
    ])
    if old_status != listing.status:
        ListingStatusHistory.objects.create(
            listing=listing,
            changed_by=request.user,
            old_status=old_status,
            new_status=listing.status,
            description=f'لغو انتشار آگهی توسط مدیر: {reason}'
        )
    ListingAdminLog.objects.create(
        listing=listing,
        admin=request.user,
        action=ListingAdminLog.Action.UNPUBLISHED,
        reason=reason
    )

    messages.success(
        request,
        'انتشار آگهی با موفقیت لغو شد.'
    )

    return redirect(
        'admin_listing_detail',
        listing_id=listing_id
    )

@user_passes_test(is_admin, login_url='login_admin')
@require_POST
def archive_listing(request, listing_id):
    listing = get_object_or_404(
        Listing,
        pk=listing_id,
        status=Listing.Status.PUBLISHED
    )

    reason = request.POST.get('reason', '').strip()

    if not reason:
        messages.error(request, 'لطفاً دلیل بایگانی آگهی را وارد کنید.')
        return redirect('admin_listing_detail', listing_id=listing_id)

    old_status = listing.status

    listing.status = Listing.Status.ARCHIVED
    listing.save(update_fields=['status', 'updated_at'])

    ListingStatusHistory.objects.create(
        listing=listing,
        changed_by=request.user,
        old_status=old_status,
        new_status=Listing.Status.ARCHIVED,
        description=f'آگهی توسط مدیر بایگانی شد. دلیل: {reason}'
    )

    ListingAdminLog.objects.create(
        listing=listing,
        admin=request.user,
        action=ListingAdminLog.Action.ARCHIVED,
        reason=reason
    )

    messages.success(request, 'آگهی با موفقیت بایگانی شد.')

    return redirect('admin_listing_detail', listing_id=listing_id)


@user_passes_test(is_admin, login_url='login_admin')
@require_POST
def restore_archived_listing(request, listing_id):

    listing = get_object_or_404(
        Listing,
        pk=listing_id,
        status=Listing.Status.ARCHIVED
    )

    old_status = listing.status

    listing.status = Listing.Status.PENDING
    listing.save(update_fields=['status', 'updated_at'])

    # ثبت تغییر وضعیت
    ListingStatusHistory.objects.create(
        listing=listing,
        changed_by=request.user,
        old_status=old_status,
        new_status=Listing.Status.PENDING,
        description='آگهی توسط مدیر از بایگانی خارج شد و برای بررسی مجدد ارسال شد.'
    )

    # ثبت عملیات مدیر
    ListingAdminLog.objects.create(
        listing=listing,
        admin=request.user,
        action=ListingAdminLog.Action.RESTORED,
        reason='بازگردانی آگهی از بایگانی توسط مدیر'
    )

    messages.success(
        request,
        'آگهی از بایگانی خارج شد و برای بررسی مجدد در انتظار تأیید قرار گرفت.'
    )
    return redirect('admin_listing_detail', listing_id=listing_id)