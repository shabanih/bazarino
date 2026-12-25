from datetime import timedelta
from decimal import Decimal, InvalidOperation

import jdatetime
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Prefetch, Q, F, Exists, OuterRef
from django.template.loader import render_to_string
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST, require_GET

from apps.categories.models import Category
from apps.chat.models import Conversation, Message
from apps.favorites.models import Favorite, ListingNote
from apps.listings.models import Listing, ListingImage, ListingAttributeValue, RecentListingView
from apps.locations.models import Neighborhood, City, Province
from apps.reports.models import Report
from web.forms import ListingCategoryForm, ListingDetailsForm, ListingLocationImageForm, ListingReviewForm, \
    DynamicListingAttributesForm

# def index(request):
#     return render(request, 'render_partials/base.html')

def site_headers_component(request):
    all_iran_selected = False
    selected_city_ids = []

    if request.user.is_authenticated:

        all_iran_selected = request.user.all_iran_selected

        if not all_iran_selected:

            selected_city_ids = list(
                request.user.selected_cities.filter(
                    is_active=True,
                    province__is_active=True
                ).values_list('id', flat=True)
            )

            # پیش‌فرض: کل ایران
            if not selected_city_ids:
                request.user.all_iran_selected = True
                request.user.save(update_fields=['all_iran_selected'])

                all_iran_selected = True

    else:

        # بررسی وضعیت انتخاب شهر مهمان
        if (
                'all_iran_selected' not in request.session
                and 'selected_city_ids' not in request.session
        ):
            request.session['all_iran_selected'] = True
            request.session['selected_city_ids'] = []

        all_iran_selected = request.session.get(
            'all_iran_selected',
            False
        )

        if not all_iran_selected:

            selected_city_ids = request.session.get(
                'selected_city_ids',
                []
            )

            selected_city_ids = list(
                City.objects.filter(
                    id__in=selected_city_ids,
                    is_active=True,
                    province__is_active=True
                ).values_list('id', flat=True)
            )

            # اگر انتخاب قبلی معتبر نباشد، کل ایران
            if not selected_city_ids:
                request.session['all_iran_selected'] = True
                request.session['selected_city_ids'] = []

                all_iran_selected = True

    provinces = Province.objects.filter(
        is_active=True
    ).prefetch_related(
        Prefetch(
            'cities',
            queryset=City.objects.filter(
                is_active=True
            ).order_by('name')
        )
    ).order_by('name')

    selected_cities = City.objects.filter(
        id__in=selected_city_ids,
        is_active=True
    ).order_by('name')

    context = {
        'provinces': provinces,
        'selected_cities': selected_cities,
        'selected_city_ids': selected_city_ids,
        'all_iran_selected': all_iran_selected,
    }
    return render(request, 'render_partials/site_header_component.html', context)

def site_footer_component(request):
    return render(request, 'render_partials/site_footer_component.html')


@ensure_csrf_cookie
def home(request):
    # ==========================================
    # دریافت شهرهای انتخاب‌شده
    # ==========================================

    selected_city_ids = []
    all_iran_selected = False

    if request.user.is_authenticated:

        all_iran_selected = request.user.all_iran_selected

        if not all_iran_selected:

            selected_city_ids = list(
                request.user.selected_cities.filter(
                    is_active=True,
                    province__is_active=True
                ).values_list('id', flat=True)
            )

            # اگر هیچ شهری انتخاب نشده باشد، کل ایران
            if not selected_city_ids:
                request.user.all_iran_selected = True
                request.user.save(
                    update_fields=['all_iran_selected']
                )
                all_iran_selected = True

    else:

        # اولین بازدید مهمان: کل ایران
        if (
                'all_iran_selected' not in request.session
                and 'selected_city_ids' not in request.session
        ):
            request.session['all_iran_selected'] = True
            request.session['selected_city_ids'] = []

        all_iran_selected = request.session.get(
            'all_iran_selected',
            False
        )

        if not all_iran_selected:

            selected_city_ids = request.session.get(
                'selected_city_ids',
                []
            )

            selected_city_ids = list(
                City.objects.filter(
                    id__in=selected_city_ids,
                    is_active=True,
                    province__is_active=True
                ).values_list('id', flat=True)
            )

            # اگر شهرهای ذخیره‌شده معتبر نباشند، کل ایران
            if not selected_city_ids:
                request.session['all_iran_selected'] = True
                request.session['selected_city_ids'] = []
                all_iran_selected = True

    # ==========================================
    # دسته‌بندی‌های اصلی
    # ==========================================

    categories = Category.objects.filter(
        parent__isnull=True,
        is_active=True
    ).order_by('sort_order', 'name')

    # ==========================================
    # تصاویر آگهی‌ها
    # ==========================================

    listing_images = ListingImage.objects.order_by(
        'sort_order', 'id'
    )

    # ==========================================
    # آگهی‌های منتشرشده
    # ==========================================

    listings = (
        Listing.objects.filter(
            status=Listing.Status.PUBLISHED
        )
        .select_related(
            'category',
            'province',
            'city',
            'neighborhood'
        )
        .prefetch_related(
            Prefetch('images', queryset=listing_images)
        )
    )

    # فیلتر شهرها
    if not all_iran_selected:

        if selected_city_ids:
            listings = listings.filter(
                city_id__in=selected_city_ids
            )
        else:
            listings = listings.none()

    # ==========================================
    # جستجوی عنوان و توضیحات
    # ==========================================

    # جستجو در عنوان، توضیحات و دسته‌بندی آگهی
    search = request.GET.get('q', '').strip()

    if search:
        listings = listings.filter(
            Q(title__icontains=search) |
            Q(description__icontains=search) |
            Q(category__name__icontains=search)
        )

    # ==========================================
    # فهرست محله‌ها
    # ==========================================

    # فهرست محله‌ها بر اساس شهرهای انتخاب‌شده
    neighborhoods = Neighborhood.objects.filter(
        is_active=True,
        city__is_active=True,
        city__province__is_active=True
    )

    if not all_iran_selected:
        neighborhoods = neighborhoods.filter(
            city_id__in=selected_city_ids
        )

    neighborhoods = neighborhoods.select_related(
        'city',
        'city__province'
    ).order_by(
        'city__name',
        'name'
    )

    # ==========================================
    # انتخاب محله
    # ==========================================

    # فیلتر بر اساس چند محله انتخاب‌شده
    selected_neighborhood_ids = request.GET.getlist('neighborhood')

    if selected_neighborhood_ids:
        # فقط شناسه‌های عددی
        selected_neighborhood_ids = [
            int(nid)
            for nid in selected_neighborhood_ids
            if nid.isdigit()
        ]

        # فقط محله‌های فعال و متعلق به شهرهای مجاز
        valid_neighborhood_ids = neighborhoods.filter(
            is_active=True
        ).values_list('id', flat=True)

        selected_neighborhood_ids = [
            nid for nid in selected_neighborhood_ids
            if nid in valid_neighborhood_ids
        ]

        listings = listings.filter(
            neighborhood_id__in=selected_neighborhood_ids,
            neighborhood__is_active=True
        )

    # ==========================================
    # حداقل قیمت
    # ==========================================

    min_price = request.GET.get('min_price', '').strip()

    if min_price:
        try:
            listings = listings.filter(
                price__gte=Decimal(min_price)
            )
        except InvalidOperation:
            min_price = ''

    # ==========================================
    # حداکثر قیمت
    # ==========================================

    max_price = request.GET.get('max_price', '').strip()

    if max_price:
        try:
            listings = listings.filter(
                price__lte=Decimal(max_price)
            )
        except InvalidOperation:
            max_price = ''

    # ==========================================
    # وضعیت کالا
    # ==========================================

    condition = request.GET.get('condition', '')

    if condition in ['new', 'used']:
        listings = listings.filter(
            condition=condition
        )

    # ==========================================
    # زمان انتشار
    # ==========================================

    published_time = request.GET.get('published_time', '')

    if published_time == 'hour':
        listings = listings.filter(
            published_at__gte=timezone.now() - timedelta(hours=1)
        )

    elif published_time in ['1', '3', '7']:
        listings = listings.filter(
            published_at__gte=timezone.now() - timedelta(
                days=int(published_time)
            )
        )

    # ==========================================
    # مرتب‌سازی و نمایش آگهی‌ها
    # ==========================================

    listings = listings.order_by(
        '-published_at',
        '-created_at'
    )[:12]

    # ==========================================
    # آگهی‌های ویژه
    # ==========================================

    featured_listings = (
        Listing.objects.filter(
            status=Listing.Status.PUBLISHED,
            featured_listings=True
        )
        .select_related(
            'category',
            'city'
        )
        .prefetch_related(
            Prefetch('images', queryset=listing_images)
        )
    )

    if not all_iran_selected:

        if selected_city_ids:
            featured_listings = featured_listings.filter(
                city_id__in=selected_city_ids
            )
        else:
            featured_listings = featured_listings.none()

    featured_listings = featured_listings.order_by(
        '-published_at'
    )

    # ==========================================
    # اطلاعات شهرهای انتخاب‌شده
    # ==========================================

    selected_cities = City.objects.filter(
        id__in=selected_city_ids,
        is_active=True,
        province__is_active=True
    ).order_by('name')

    selected_province_ids = list(
        City.objects.filter(
            id__in=selected_city_ids
        ).values_list(
            'province_id',
            flat=True
        ).distinct()
    )

    # ==========================================
    # Context
    # ==========================================

    context = {
        'categories': categories,
        'listings': listings,
        'featured_listings': featured_listings,
        'neighborhoods': neighborhoods,
        'selected_province_ids': selected_province_ids,

        'selected_cities': selected_cities,
        'selected_city_ids': selected_city_ids,
        'all_iran_selected': all_iran_selected,

        'search': search,
        'selected_neighborhood_ids': selected_neighborhood_ids,
        'min_price': min_price,
        'max_price': max_price,
        'selected_condition': condition,
        'selected_published_time': published_time,
    }

    return render(request, 'home.html', context)


@require_POST
def select_city(request):
    all_iran = request.POST.get('all_iran_selected') == '1'

    city_ids = request.POST.getlist('city_ids')
    removed_city_ids = request.POST.getlist('removed_city_ids')

    # انتخاب کل ایران
    if all_iran:

        if request.user.is_authenticated:

            request.user.selected_cities.clear()
            request.user.all_iran_selected = True

            request.user.save(
                update_fields=['all_iran_selected']
            )

        else:

            request.session['all_iran_selected'] = True
            request.session['selected_city_ids'] = []
            request.session.modified = True

        return redirect('/')

    # اعتبارسنجی شهرهای جدید
    city_ids = list(set(
        city_id for city_id in city_ids
        if city_id.isdigit()
    ))

    removed_city_ids = list(set(
        city_id for city_id in removed_city_ids
        if city_id.isdigit()
    ))

    valid_cities = City.objects.filter(
        is_active=True,
        province__is_active=True
    )

    valid_ids = set(
        valid_cities.filter(
            id__in=city_ids
        ).values_list('id', flat=True)
    )

    removed_ids = set(
        valid_cities.filter(
            id__in=removed_city_ids
        ).values_list('id', flat=True)
    )

    if request.user.is_authenticated:

        # شهرهای قبلی
        previous_ids = set(
            request.user.selected_cities.values_list(
                'id', flat=True
            )
        )

        # اضافه کردن شهرهای جدید و حذف مواردی که کاربر
        # با ضربدر حذف کرده است
        final_ids = (previous_ids | valid_ids) - removed_ids

        if not final_ids:
            messages.error(
                request,
                'حداقل یک شهر را انتخاب کنید.'
            )

            return redirect('/')

        request.user.selected_cities.set(final_ids)

        request.user.all_iran_selected = False

        request.user.save(
            update_fields=['all_iran_selected']
        )

    else:

        previous_ids = set(
            request.session.get('selected_city_ids', [])
        )

        final_ids = (previous_ids | valid_ids) - removed_ids

        if not final_ids:
            messages.error(
                request,
                'حداقل یک شهر را انتخاب کنید.'
            )

            return redirect('/')

        request.session['selected_city_ids'] = list(final_ids)
        request.session['all_iran_selected'] = False
        request.session.modified = True

    return redirect('/')


def category_detail(request, slug):
    # دسته‌بندی انتخاب‌شده
    category = get_object_or_404(
        Category,
        slug=slug,
        is_active=True
    )

    # زیرمجموعه‌های دسته‌بندی
    subcategories = Category.objects.filter(
        parent=category,
        is_active=True
    ).order_by('sort_order', 'name')

    # تصاویر آگهی‌ها
    listing_images = ListingImage.objects.order_by(
        'sort_order', 'id'
    )

    # آگهی‌های همین دسته
    listings = (
        Listing.objects.filter(
            category=category,
            status=Listing.Status.PUBLISHED
        )
        .select_related(
            'category',
            'province',
            'city',
            'neighborhood'
        )
        .prefetch_related(
            Prefetch('images', queryset=listing_images)
        )
        .order_by('-published_at', '-created_at')
    )

    context = {
        'category': category,
        'subcategories': subcategories,
        'listings': listings[:12],
    }

    return render(
        request,
        'category_detail.html',
        context
    )


@login_required
def create_listing(request):

    category_form = ListingCategoryForm(
        request.POST or None
    )

    details_form = ListingDetailsForm(
        request.POST or None
    )

    location_form = ListingLocationImageForm(
        request.POST or None,
        request.FILES or None
    )

    review_form = ListingReviewForm(
        request.POST or None
    )

    category = None

    # تشخیص دسته‌بندی انتخاب‌شده
    if request.method == 'POST' and category_form.is_valid():
        category = category_form.cleaned_data['category']

    attributes_form = DynamicListingAttributesForm(
        request.POST or None,
        category=category
    )

    if request.method == 'POST':

        category_valid = category_form.is_valid()
        details_valid = details_form.is_valid()
        location_valid = location_form.is_valid()
        review_valid = review_form.is_valid()
        attributes_valid = attributes_form.is_valid()

        # حداکثر ۸ تصویر
        images = location_form.cleaned_data.get('images', []) if location_valid else []

        if len(images) > 8:
            location_form.add_error(
                'images',
                'حداکثر می‌توانید ۸ تصویر برای آگهی انتخاب کنید.'
            )
            location_valid = False

        if (
            category_valid
            and details_valid
            and location_valid
            and review_valid
            and attributes_valid
        ):

            try:
                with transaction.atomic():

                    data = details_form.cleaned_data
                    location = location_form.cleaned_data

                    listing = Listing(
                        seller=request.user,
                        category=category,
                        title=data['title'],
                        description=data['description'],
                        transaction_type=data['transaction_type'],
                        price=(
                            data['price']
                            if data['transaction_type'] == 'sale'
                            else None
                        ),
                        is_negotiable=data['is_negotiable'],
                        condition=data['condition'],
                        province=location['province'],
                        city=location['city'],
                        neighborhood=location['neighborhood'],
                        status=Listing.Status.PENDING,
                    )

                    listing.full_clean()
                    listing.save()

                    # ذخیره تصاویر
                    for index, image in enumerate(images):
                        listing_image = ListingImage(
                            listing=listing,
                            image=image,
                            sort_order=index
                        )
                        listing_image.full_clean()
                        listing_image.save()

                    # ذخیره ویژگی‌های اختصاصی دسته‌بندی
                    attribute_values = (
                        attributes_form.get_attribute_values()
                    )

                    for attribute_id, value in attribute_values.items():

                        if hasattr(value, 'isoformat'):
                            value = value.isoformat()

                        elif isinstance(value, Decimal):
                            value = str(value)

                        attribute_value = ListingAttributeValue(
                            listing=listing,
                            attribute_id=attribute_id,
                            value=value
                        )

                        attribute_value.full_clean()
                        attribute_value.save()

                messages.success(
                    request,
                    'آگهی شما با موفقیت ثبت شد و در انتظار بررسی است.'
                )

                return redirect('create_listing')

            except ValidationError as error:
                messages.error(
                    request,
                    'اطلاعات واردشده معتبر نیست. لطفاً موارد را بررسی کنید.'
                )

    context = {
        'category_form': category_form,
        'details_form': details_form,
        'location_form': location_form,
        'review_form': review_form,
        'attributes_form': attributes_form,

        'categories': list(
            Category.objects.filter(is_active=True).values(
                'id', 'name', 'parent_id'
            )
        ),
        'provinces': list(
            Province.objects.filter(is_active=True).values(
                'id', 'name'
            )
        ),

        'cities': list(
            City.objects.filter(is_active=True).values(
                'id', 'name', 'province_id'
            )
        ),

        'neighborhoods': list(
            Neighborhood.objects.filter(is_active=True).values(
                'id', 'name', 'city_id'
            )
        ),
    }

    return render(
        request,
        'create_listing.html',
        context
    )

@login_required
def my_listings(request):

    listings = Listing.objects.filter(
        seller=request.user
    ).select_related(
        'category',
        'city',
        'province'
    ).prefetch_related(
        'images'
    ).order_by('-created_at')

    context = {
        'listings': listings,
        'total_count': listings.count(),
        'published_count': listings.filter(
            status=Listing.Status.PUBLISHED
        ).count(),
        'pending_count': listings.filter(
            status=Listing.Status.PENDING
        ).count(),
        'rejected_count': listings.filter(
            status=Listing.Status.REJECTED
        ).count(),
    }

    return render(request, 'my_listings.html', context)


@require_GET
def listing_attributes(request):
    category_id = request.GET.get('category_id')

    if not category_id:
        return HttpResponse('', status=400)

    try:
        category = Category.objects.get(
            id=category_id,
            is_active=True
        )
    except Category.DoesNotExist:
        return HttpResponse('', status=404)

    attributes_form = DynamicListingAttributesForm(
        category=category
    )

    html = render_to_string(
        'render_partials/listing_attributes_fields.html',
        {'attributes_form': attributes_form},
        request=request
    )

    return HttpResponse(html)


def listing_detail(request, pk):
    listing = get_object_or_404(
        Listing.objects.select_related(
            'seller',
            'category',
            'province',
            'city',
            'neighborhood',
        ).prefetch_related(
            'images',
            'attribute_values__attribute__options',
        ),
        pk=pk,
        status=Listing.Status.PUBLISHED,
    )

    # افزایش تعداد بازدید
    Listing.objects.filter(pk=listing.pk).update(
        view_count=F('view_count') + 1
    )
    # ثبت بازدید اخیر برای کاربران واردشده

    if request.user.is_authenticated:

        RecentListingView.objects.update_or_create(
            user=request.user,
            listing=listing,
            defaults={
                'viewed_at': timezone.now()
            }
        )

        # نگهداری حداکثر ۵۰ بازدید اخیر
        old_views = RecentListingView.objects.filter(
            user=request.user
        ).order_by('-viewed_at')[50:]

        old_ids = list(old_views.values_list('id', flat=True))

        if old_ids:
            RecentListingView.objects.filter(
                id__in=old_ids
            ).delete()

    if listing.category.parent_id:
        similar_categories = Listing.objects.filter(
            status=Listing.Status.PUBLISHED,
            category__parent_id=listing.category.parent_id,
        )
    else:
        similar_categories = Listing.objects.filter(
            status=Listing.Status.PUBLISHED,
            category=listing.category,
        )

    # similar_listings = similar_categories.exclude(
    #     pk=listing.pk
    # ).prefetch_related(
    #     'images'
    # ).order_by(
    #     '-published_at'
    # )[:12]
    similar_listings = Listing.objects.all()

    gallery_images = [
        {
            'url': image.image.url,
            'alt': image.alt_text or listing.title,
        }
        for image in listing.images.all()
    ]

    listing.refresh_from_db(fields=['view_count'])

    user_note = None

    if request.user.is_authenticated:
        user_note = ListingNote.objects.filter(
            user=request.user,
            listing=listing
        ).first()

    vehicle_category = listing.category

    is_vehicle = False

    while vehicle_category:
        if vehicle_category.slug == 'vehicles':
            is_vehicle = True
            break

        vehicle_category = vehicle_category.parent

    category_breadcrumb = []
    current_category = listing.category

    while current_category:
        category_breadcrumb.insert(0, current_category)
        current_category = current_category.parent

    return render(request, 'listing_detail.html', {
        'listing': listing,
        'similar_listings': similar_listings,
        'gallery_images': gallery_images,
        'user_note': user_note,
        'is_vehicle': is_vehicle,
        'category_breadcrumb': category_breadcrumb,
        'report_reasons': Report.REASON_CHOICES,
    })


@login_required
@require_POST
def toggle_favorite(request, listing_id):

    listing = get_object_or_404(
        Listing,
        id=listing_id,
        status=Listing.Status.PUBLISHED
    )

    favorite = Favorite.objects.filter(
        user=request.user,
        listing=listing
    ).first()

    if favorite:
        favorite.delete()
        is_favorite = False
    else:
        Favorite.objects.create(
            user=request.user,
            listing=listing
        )
        is_favorite = True

    return JsonResponse({
        'success': True,
        'is_favorite': is_favorite,
    })


@login_required
@require_POST
def save_listing_note(request, listing_id):

    listing = get_object_or_404(
        Listing,
        pk=listing_id,
        status=Listing.Status.PUBLISHED
    )

    content = request.POST.get('content', '').strip()

    if not content:
        messages.error(request, 'متن یادداشت نمی‌تواند خالی باشد.')
        return redirect('listing_detail', pk=listing.id)

    ListingNote.objects.update_or_create(
        user=request.user,
        listing=listing,
        defaults={'content': content}
    )

    messages.success(request, 'یادداشت شما با موفقیت ذخیره شد.')

    return redirect('listing_detail', pk=listing.id)


@login_required
@require_POST
def delete_listing_note(request, listing_id):

    listing = get_object_or_404(
        Listing,
        pk=listing_id,
        status=Listing.Status.PUBLISHED
    )

    ListingNote.objects.filter(
        user=request.user,
        listing=listing
    ).delete()

    messages.success(request, 'یادداشت شما حذف شد.')

    return redirect('listing_detail', pk=listing.id)

@login_required
@require_POST
def create_listing_report(request, listing_id):

    listing = get_object_or_404(
        Listing,
        pk=listing_id,
        status=Listing.Status.PUBLISHED
    )

    # جلوگیری از گزارش آگهی خود کاربر
    if listing.seller_id == request.user.id:
        messages.error(request, 'نمی‌توانید آگهی خودتان را گزارش کنید.')
        return redirect('listing_detail', pk=listing.id)

    reason = request.POST.get('reason', '').strip()
    description = request.POST.get('description', '').strip()

    # بررسی معتبر بودن دلیل گزارش
    valid_reasons = dict(Report.REASON_CHOICES)

    if reason not in valid_reasons:
        messages.error(request, 'لطفاً دلیل گزارش را انتخاب کنید.')
        return redirect('listing_detail', pk=listing.id)

    report = Report(
        reporter=request.user,
        reported_listing=listing,
        reason=reason,
        description=description,
    )

    try:
        report.full_clean()
        report.save()

        messages.success(
            request,
            'گزارش شما با موفقیت ثبت شد و پس از بررسی کارشناسان رسیدگی خواهد شد.'
        )

    except ValidationError:
        messages.error(request, 'اطلاعات گزارش معتبر نیست.')

    return redirect('listing_detail', pk=listing.id)


# =================== Chat Views =====================
@login_required
@require_POST
def start_conversation(request, listing_id):

    listing = get_object_or_404(
        Listing,
        pk=listing_id,
        status=Listing.Status.PUBLISHED
    )

    if listing.seller_id == request.user.id:
        messages.error(request, 'نمی‌توانید با خودتان گفتگو کنید.')
        return redirect('listing_detail', pk=listing.id)

    if listing.contact_method not in ['chat', 'both']:
        messages.error(request, 'امکان گفت‌وگو برای این آگهی فعال نیست.')
        return redirect('listing_detail', pk=listing.id)

    with transaction.atomic():

        conversation, created = Conversation.objects.get_or_create(
            listing=listing,
            buyer=request.user,
            defaults={
                'seller': listing.seller,
            }
        )

        if not created:
            conversation.buyer_archived = False
            conversation.seller_archived = False

            conversation.save(update_fields=[
                'buyer_archived',
                'seller_archived',
            ])

    return redirect(
        f'/chat/?conversation={conversation.id}'
    )


@login_required
def chat_list(request):

    conversations = Conversation.objects.filter(
        Q(buyer=request.user, buyer_archived=False) |
        Q(seller=request.user, seller_archived=False)
    ).annotate(
        has_messages=Exists(
            Message.objects.filter(
                conversation_id=OuterRef('pk')
            )
        )
    ).filter(
        has_messages=True
    ).select_related(
        'listing',
        'buyer',
        'seller',
    ).prefetch_related(
        'messages'
    ).order_by('-updated_at')

    conversation_id = request.GET.get('conversation')

    selected_conversation = None
    chat_messages = []

    if conversation_id:

        # ابتدا بررسی می‌کنیم کاربر عضو این گفت‌وگو باشد
        selected_conversation = get_object_or_404(
            Conversation.objects.filter(
                Q(buyer=request.user, buyer_archived=False) |
                Q(seller=request.user, seller_archived=False)
            ).select_related(
                'listing',
                'buyer',
                'seller',
            ),
            pk=conversation_id
        )

        # پیام‌های گفت‌وگو
        chat_messages = selected_conversation.messages.select_related(
            'sender'
        ).order_by('created_at')

        # خوانده‌شدن پیام‌های دریافتی
        selected_conversation.messages.filter(
            is_read=False
        ).exclude(
            sender=request.user
        ).update(is_read=True)

    chat_message_days = []

    if selected_conversation:
        messages_list = list(chat_messages)

        current_day = None
        current_group = None

        for message in messages_list:
            local_datetime = timezone.localtime(message.created_at)
            message_day = local_datetime.date()

            if message_day != current_day:
                jalali_date = jdatetime.date.fromgregorian(
                    date=message_day
                )

                date_label = jalali_date.strftime('%Y/%m/%d')
                date_label = date_label.translate(
                    str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')
                )

                current_group = {
                    'date': date_label,
                    'messages': [],
                }

                chat_message_days.append(current_group)
                current_day = message_day

            current_group['messages'].append(message)

    for conversation in conversations:
        local_datetime = timezone.localtime(conversation.updated_at)

        jalali_date = jdatetime.date.fromgregorian(
            date=local_datetime.date()
        )

        conversation.display_date = jalali_date.strftime('%Y/%m/%d').translate(
            str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')
        )

    return render(request, 'chat_home.html', {
        'conversations': conversations,
        'selected_conversation': selected_conversation,
        'chat_messages': chat_messages,
        'chat_message_days': chat_message_days,
    })


@login_required
@require_POST
def cleanup_empty_conversation(request, conversation_id):

    with transaction.atomic():

        conversation = get_object_or_404(
            Conversation.objects.select_for_update().filter(
                Q(buyer=request.user) | Q(seller=request.user)
            ),
            pk=conversation_id
        )

        # فقط گفت‌وگوی بدون پیام حذف شود
        if not Message.objects.filter(
            conversation_id=conversation.id
        ).exists():

            conversation.delete()

    return JsonResponse({'success': True})

@login_required
def chat_detail(request, conversation_id):

    conversation = get_object_or_404(
        Conversation.objects.select_related(
            'listing',
            'buyer',
            'seller',
        ),
        Q(buyer=request.user) | Q(seller=request.user),
        pk=conversation_id
    )

    # رفع آرشیو برای کاربری که دوباره وارد گفتگو شده است
    if conversation.buyer_id == request.user.id and conversation.buyer_archived:
        conversation.buyer_archived = False
        conversation.save(update_fields=['buyer_archived'])

    elif conversation.seller_id == request.user.id and conversation.seller_archived:
        conversation.seller_archived = False
        conversation.save(update_fields=['seller_archived'])

    # پیام‌های دریافتی خوانده شوند
    conversation.messages.filter(
        is_read=False
    ).exclude(
        sender=request.user
    ).update(is_read=True)

    chat_messages = conversation.messages.select_related(
        'sender'
    ).order_by('created_at')

    return render(request, 'chat_home.html', {
        'conversation': conversation,
        'chat_messages': chat_messages,
    })


@login_required
@require_POST
def send_message(request, conversation_id):

    conversation = get_object_or_404(
        Conversation.objects.select_related('buyer', 'seller'),
        Q(buyer=request.user) | Q(seller=request.user),
        pk=conversation_id
    )

    body = request.POST.get('body', '').strip()
    uploaded_file = request.FILES.get('file')

    # حداقل متن یا فایل باید وجود داشته باشد
    if not body and not uploaded_file:
        messages.error(request, 'لطفاً متن پیام یا فایل پیوست را وارد کنید.')
        return redirect(f'/chat/?conversation={conversation.id}')

    try:
        with transaction.atomic():

            message = Message(
                conversation=conversation,
                sender=request.user,
                body=body,
                file=uploaded_file,
            )

            # اعتبارسنجی متن، فایل و فرستنده
            message.full_clean()
            message.save()

            # فعال‌کردن گفتگو برای طرف مقابل
            if conversation.buyer_id == request.user.id:
                conversation.seller_archived = False
                conversation.save(
                    update_fields=['updated_at', 'seller_archived']
                )
            else:
                conversation.buyer_archived = False
                conversation.save(
                    update_fields=['updated_at', 'buyer_archived']
                )

    except ValidationError as e:
        messages.error(request, e.messages[0] if hasattr(e, 'messages') else str(e))

    return redirect(f'/chat/?conversation={conversation.id}')


@login_required
@require_POST
def archive_conversation(request, conversation_id):

    conversation = get_object_or_404(
        Conversation.objects.filter(
            Q(buyer=request.user) | Q(seller=request.user)
        ),
        pk=conversation_id
    )

    if conversation.buyer_id == request.user.id:
        conversation.buyer_archived = True
        conversation.save(update_fields=['buyer_archived'])

    else:
        conversation.seller_archived = True
        conversation.save(update_fields=['seller_archived'])

    messages.success(request, 'گفت‌وگو به آرشیو منتقل شد.')

    return redirect('chat_list')


@login_required
def favorite_list(request):

    favorites = Favorite.objects.filter(
        user=request.user,
        listing__status='published'
    ).select_related(
        'listing',
        'listing__category',
        'listing__city',
        'listing__province'
    ).prefetch_related(
        'listing__images'
    )

    context = {
        'favorites': favorites,
        'total_count': favorites.count(),
    }

    return render(
        request,
        'favorite_list.html',
        context
    )



@login_required
@require_POST
def remove_favorite(request, listing_id):

    favorite = get_object_or_404(
        Favorite,
        user=request.user,
        listing_id=listing_id
    )

    favorite.delete()

    return redirect('favorite_list')



@login_required
def recent_listing_views(request):

    recent_views = RecentListingView.objects.filter(
        user=request.user,
        listing__status='published'
    ).select_related(
        'listing',
        'listing__category',
        'listing__city',
        'listing__province'
    ).prefetch_related(
        'listing__images'
    ).order_by('-viewed_at')[:20]

    context = {
        'recent_views': recent_views,
        'total_count': recent_views.count(),
    }

    return render(
        request,
        'recent_listing_views.html',
        context
    )
