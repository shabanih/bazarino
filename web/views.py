from datetime import timedelta
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Prefetch, Q
from django.template.loader import render_to_string
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST, require_GET

from apps.categories.models import Category
from apps.listings.models import Listing, ListingImage, ListingAttributeValue
from apps.locations.models import Neighborhood, City, Province
from web.forms import ListingCategoryForm, ListingDetailsForm, ListingLocationImageForm, ListingReviewForm, \
    DynamicListingAttributesForm


def base(request):
    # تصاویر آگهی‌ها
    listing_images = ListingImage.objects.order_by(
        'sort_order', 'id'
    )

    # آگهی‌های ویژه (بدون اعمال فیلترهای عمومی)
    featured_listings = (
        Listing.objects.filter(
            status=Listing.Status.PUBLISHED,
            featured_listings=True
        )
        .select_related('category', 'city')
        .prefetch_related(
            Prefetch('images', queryset=listing_images)
        )
        .order_by('-published_at')[:3]
    )
    return render(request, 'partials/base.html', {'featured_listings': featured_listings})


def site_header_component(request):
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

    return render(
        request,
        'partials/header_component.html',
        context
    )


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
    )[:4]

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
        'partials/listing_attributes_fields.html',
        {'attributes_form': attributes_form},
        request=request
    )

    return HttpResponse(html)