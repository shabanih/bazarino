from datetime import timedelta
from decimal import Decimal, InvalidOperation

from django.shortcuts import render, get_object_or_404
from django.db.models import Prefetch, Q
from django.utils import timezone

from apps.categories.models import Category
from apps.listings.models import Listing, ListingImage
from apps.locations.models import Neighborhood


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
    return render(request,'partials/base.html',{'featured_listings': featured_listings})


def home(request):

    # دسته‌بندی‌های اصلی
    categories = Category.objects.filter(
        parent__isnull=True,
        is_active=True
    ).order_by('sort_order', 'name')

    # تصاویر آگهی‌ها
    listing_images = ListingImage.objects.order_by(
        'sort_order', 'id'
    )

    # آگهی‌های منتشرشده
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

    # جستجوی عنوان و توضیحات
    search = request.GET.get('q', '').strip()

    if search:
        listings = listings.filter(
            Q(title__icontains=search) |
            Q(description__icontains=search)
        )

    # انتخاب محله
    neighborhood_id = request.GET.get('neighborhood', '')

    if neighborhood_id.isdigit():
        listings = listings.filter(
            neighborhood_id=neighborhood_id
        )

    # حداقل قیمت
    min_price = request.GET.get('min_price', '').strip()

    if min_price:
        try:
            listings = listings.filter(
                price__gte=Decimal(min_price)
            )
        except InvalidOperation:
            min_price = ''

    # حداکثر قیمت
    max_price = request.GET.get('max_price', '').strip()

    if max_price:
        try:
            listings = listings.filter(
                price__lte=Decimal(max_price)
            )
        except InvalidOperation:
            max_price = ''

    # وضعیت کالا
    condition = request.GET.get('condition', '')

    if condition in ['new', 'used']:
        listings = listings.filter(
            condition=condition
        )

    # زمان انتشار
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

    # مرتب‌سازی و نمایش
    listings = listings.order_by(
        '-published_at',
        '-created_at'
    )

    # چهار آگهی در هر ردیف با توجه به قالب صفحه
    listings = listings[:12]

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

    # فهرست محله‌ها
    neighborhoods = Neighborhood.objects.filter(
        is_active=True
    ).select_related('city').order_by(
        'city__name',
        'name'
    )

    context = {
        'categories': categories,
        'listings': listings,
        'featured_listings': featured_listings,
        'neighborhoods': neighborhoods,

        'search': search,
        'selected_neighborhood': neighborhood_id,
        'min_price': min_price,
        'max_price': max_price,
        'selected_condition': condition,
        'selected_published_time': published_time,
    }

    return render(request, 'home.html', context)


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
