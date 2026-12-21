from datetime import timedelta
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Prefetch, Q
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST

from apps.categories.models import Category
from apps.listings.models import Listing, ListingImage
from apps.locations.models import Neighborhood, City, Province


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
    # ادامه کد قبلی بدون تغییر
    # ==========================================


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

    search = request.GET.get('q', '').strip()

    if search:
        listings = listings.filter(
            Q(title__icontains=search) |
            Q(description__icontains=search)
        )

    # ==========================================
    # انتخاب محله
    # ==========================================

    neighborhood_id = request.GET.get('neighborhood', '')

    if neighborhood_id.isdigit():
        listings = listings.filter(
            neighborhood_id=neighborhood_id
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
    )[:3]

    # ==========================================
    # فهرست محله‌ها
    # ==========================================

    neighborhoods = Neighborhood.objects.filter(
        is_active=True
    )

    if not all_iran_selected:
        neighborhoods = neighborhoods.filter(
            city_id__in=selected_city_ids
        )

    neighborhoods = neighborhoods.select_related(
        'city'
    ).order_by(
        'city__name',
        'name'
    )

    # ==========================================
    # اطلاعات شهرهای انتخاب‌شده
    # ==========================================

    selected_cities = City.objects.filter(
        id__in=selected_city_ids,
        is_active=True,
        province__is_active=True
    ).order_by('name')

    # ==========================================
    # Context
    # ==========================================

    context = {
        'categories': categories,
        'listings': listings,
        'featured_listings': featured_listings,
        'neighborhoods': neighborhoods,

        'selected_cities': selected_cities,
        'selected_city_ids': selected_city_ids,
        'all_iran_selected': all_iran_selected,

        'search': search,
        'selected_neighborhood': neighborhood_id,
        'min_price': min_price,
        'max_price': max_price,
        'selected_condition': condition,
        'selected_published_time': published_time,
    }

    return render(request, 'home.html', context)



@require_POST
def select_city(request):

    # انتخاب کل ایران
    all_iran = request.POST.get('all_iran_selected') == '1'

    # دریافت شناسه شهرهای انتخاب‌شده
    city_ids = request.POST.getlist('city_ids')

    if all_iran:

        if request.user.is_authenticated:
            request.user.selected_cities.clear()
            request.user.all_iran_selected = True
            request.user.save(update_fields=['all_iran_selected'])

        else:
            request.session['all_iran_selected'] = True
            request.session['selected_city_ids'] = []

    else:

        # اعتبارسنجی شناسه شهرها
        city_ids = list(set(
            city_id for city_id in city_ids
            if city_id.isdigit()
        ))

        cities = City.objects.filter(
            id__in=city_ids,
            is_active=True,
            province__is_active=True
        )

        # حداقل یک شهر باید انتخاب شود
        if not cities.exists():
            messages.error(
                request,
                'لطفاً حداقل یک شهر را انتخاب کنید.'
            )
            return redirect('/')

        # ذخیره برای کاربر واردشده
        if request.user.is_authenticated:

            request.user.selected_cities.set(cities)

            request.user.all_iran_selected = False

            request.user.save(
                update_fields=['all_iran_selected']
            )

        # ذخیره برای کاربر مهمان
        else:

            request.session['all_iran_selected'] = False

            request.session['selected_city_ids'] = list(
                cities.values_list('id', flat=True)
            )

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
