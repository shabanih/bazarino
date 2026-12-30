from datetime import timedelta
from decimal import Decimal, InvalidOperation
import requests
import jdatetime
from django.conf import settings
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

from apps.categories.models import Category, CategoryAttribute
from apps.chat.models import Conversation, Message
from apps.favorites.models import Favorite, ListingNote
from apps.listings.models import Listing, ListingImage, ListingAttributeValue, RecentListingView, ListingEditHistory, \
    ListingStatusHistory, ListingPromotion, ListingPromotionPrice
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


def terms(request):
    return render(request, 'terms.html')


def about(request):
    context = {
        'contact_phone': '',
        'contact_email': '',
        'contact_address': '',
    }

    return render(request, 'aboutUs.html', context)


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
    # دسته‌بندی‌ها
    # ==========================================

    categories = Category.objects.filter(
        parent__isnull=True,
        is_active=True
    ).order_by('sort_order', 'name')

    selected_category_slug = request.GET.get(
        'category', ''
    ).strip()

    selected_category = None
    category_ids = []

    category_path = []
    sidebar_categories = Category.objects.none()

    if selected_category_slug:

        selected_category = get_object_or_404(
            Category,
            slug=selected_category_slug,
            is_active=True
        )

        # ======================================
        # دریافت خود دسته و تمام زیرمجموعه‌ها
        # ======================================

        category_ids = [selected_category.id]
        current_ids = [selected_category.id]

        while current_ids:
            children = list(
                Category.objects.filter(
                    parent_id__in=current_ids,
                    is_active=True
                ).values_list('id', flat=True)
            )

            category_ids.extend(children)
            current_ids = children

        # ======================================
        # تعیین شاخه‌ای که باید در سایدبار باز باشد
        # ======================================

        has_children = Category.objects.filter(
            parent=selected_category,
            is_active=True
        ).exists()

        if has_children:
            # اگر دسته انتخاب‌شده زیرمجموعه دارد،
            # خودش والد شاخه بازشده است.
            sidebar_parent = selected_category

        else:
            # اگر دسته انتخاب‌شده برگ درخت است،
            # والد آن باید باز بماند.
            sidebar_parent = selected_category.parent

        # ======================================
        # ساخت مسیر از ریشه تا والد شاخه بازشده
        # ======================================

        current_category = sidebar_parent

        while current_category:
            category_path.insert(0, current_category)

            current_category = current_category.parent

        # ======================================
        # فقط فرزندان والد شاخه فعلی
        # ======================================

        if sidebar_parent:
            sidebar_categories = Category.objects.filter(
                parent=sidebar_parent,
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

    # ==========================================
    # فیلتر شهرها
    # ==========================================

    if not all_iran_selected:

        if selected_city_ids:
            listings = listings.filter(
                city_id__in=selected_city_ids
            )
        else:
            listings = listings.none()

    # ==========================================
    # فیلتر دسته‌بندی
    # ==========================================

    if selected_category:
        listings = listings.filter(
            category_id__in=category_ids
        )

    # ==========================================
    # جستجوی عنوان و توضیحات
    # ==========================================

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

    selected_neighborhood_ids = request.GET.getlist(
        'neighborhood'
    )

    if selected_neighborhood_ids:
        selected_neighborhood_ids = [
            int(nid)
            for nid in selected_neighborhood_ids
            if nid.isdigit()
        ]

        valid_neighborhood_ids = neighborhoods.values_list(
            'id',
            flat=True
        )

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

    min_price = request.GET.get(
        'min_price', ''
    ).strip()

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

    max_price = request.GET.get(
        'max_price', ''
    ).strip()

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

    published_time = request.GET.get(
        'published_time', ''
    )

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

        'selected_category': selected_category,
        'selected_category_slug': selected_category_slug,
        'category_path': category_path,
        'sidebar_categories': sidebar_categories,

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



@login_required
@require_POST
def create_listing_promotion(request, listing_id):

    listing = get_object_or_404(
        Listing,
        pk=listing_id,
        seller=request.user,
        status=Listing.Status.PUBLISHED
    )

    promotion_type = request.POST.get('promotion_type', '').strip()

    try:
        duration_days = int(request.POST.get('duration_days', 0))
    except (TypeError, ValueError):
        messages.error(request, 'تعداد روز انتخاب‌شده معتبر نیست.')
        return redirect('my_listings')

    if promotion_type not in [
        ListingPromotion.PromotionType.FEATURED,
        ListingPromotion.PromotionType.PINNED,
    ]:
        messages.error(request, 'نوع ارتقای انتخاب‌شده معتبر نیست.')
        return redirect('my_listings')

    if not 1 <= duration_days <= 30:
        messages.error(request, 'مدت ارتقا باید بین ۱ تا ۳۰ روز باشد.')
        return redirect('my_listings')

    promotion_price = get_object_or_404(
        ListingPromotionPrice,
        promotion_type=promotion_type,
        is_active=True
    )

    amount = promotion_price.daily_price * duration_days

    promotion = ListingPromotion.objects.create(
        listing=listing,
        promotion_type=promotion_type,
        duration_days=duration_days,
        amount=amount,
        payment_status=ListingPromotion.PaymentStatus.PENDING,
    )

    messages.success(
        request,
        f'سفارش ارتقای آگهی ثبت شد. مبلغ قابل پرداخت: {amount:,} تومان'
    )

    return redirect('my_listings')



@login_required
def listing_promotion_page(request, listing_id):

    listing = get_object_or_404(
        Listing,
        pk=listing_id,
        seller=request.user,
        status=Listing.Status.PUBLISHED
    )

    promotion_prices = ListingPromotionPrice.objects.filter(
        is_active=True
    )

    return render(
        request,
        'listing_promotion.html',
        {
            'listing': listing,
            'promotion_prices': promotion_prices,
        }
    )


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


@login_required
def category_detail(request, slug):
    category = get_object_or_404(
        Category,
        slug=slug,
        is_active=True
    )

    # زیرمجموعه‌های مستقیم
    subcategories = Category.objects.filter(
        parent=category,
        is_active=True
    ).order_by('sort_order', 'name')

    # دریافت تمام دسته‌های زیرمجموعه در همه سطوح
    category_ids = [category.id]
    current_ids = [category.id]

    while current_ids:
        children = list(
            Category.objects.filter(
                parent_id__in=current_ids,
                is_active=True
            ).values_list('id', flat=True)
        )

        category_ids.extend(children)
        current_ids = children

    listing_images = ListingImage.objects.order_by(
        'sort_order', 'id'
    )

    # آگهی‌های دسته اصلی و تمام زیرمجموعه‌ها
    listings = (
        Listing.objects.filter(
            category_id__in=category_ids,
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

    context = {
        'category': category,
        'subcategories': subcategories,
        'featured_listings': featured_listings,
        'listings': listings[:12],
    }

    return render(
        request,
        'category_detail.html',
        context
    )


def get_attribute_display_value(attribute, value):
    """
    تولید مقدار نمایشی ویژگی بر اساس نوع آن
    """

    if hasattr(value, 'isoformat'):
        value = value.isoformat()

    elif isinstance(value, Decimal):
        value = str(value)

    if attribute.field_type == 'select':

        option = attribute.options.filter(
            value=str(value)
        ).first()

        return option.label if option else value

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

            return '، '.join(labels)

    elif attribute.field_type == 'boolean':

        if value is True or str(value).lower() in ['true', '1']:
            return 'بله'

        elif value is False or str(value).lower() in ['false', '0']:
            return 'خیر'

    return value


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
                        latitude=request.POST.get('latitude') or None,
                        longitude=request.POST.get('longitude') or None,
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
                    attribute_values = attributes_form.get_attribute_values()

                    for attribute_id, value in attribute_values.items():

                        attribute = CategoryAttribute.objects.get(
                            pk=attribute_id
                        )

                        if hasattr(value, 'isoformat'):
                            value = value.isoformat()

                        elif isinstance(value, Decimal):
                            value = str(value)

                        display_value = get_attribute_display_value(
                            attribute,
                            value
                        )

                        attribute_value = ListingAttributeValue(
                            listing=listing,
                            attribute=attribute,
                            value=value,
                            display_value=display_value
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
    latitude = request.POST.get('latitude', '')
    longitude = request.POST.get('longitude', '')
    selected_location = request.POST.get('selected_location', '')
    context = {
        'NESHAN_WEB_KEY': settings.NESHAN_WEB_KEY,
        'category_form': category_form,
        'details_form': details_form,
        'location_form': location_form,
        'review_form': review_form,
        'attributes_form': attributes_form,

        'latitude': latitude,
        'longitude': longitude,
        'selected_location': selected_location,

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
def edit_listing(request, pk):
    # فقط آگهی‌های متعلق به کاربر و دارای وضعیت مجاز
    listing = get_object_or_404(
        Listing.objects.prefetch_related(
            'images',
            'attribute_values__attribute__options'
        ),
        pk=pk,
        seller=request.user,
        status__in=[
            Listing.Status.PUBLISHED,
            Listing.Status.REJECTED,
            Listing.Status.UNPUBLISHED,
            Listing.Status.EXPIRED,
        ]
    )

    # مقادیر اولیه فرم‌ها
    initial_details = {
        'title': listing.title,
        'description': listing.description,
        'contact_method': listing.contact_method,
        'transaction_type': listing.transaction_type,
        'price': listing.price,
        'is_negotiable': listing.is_negotiable,
        'condition': listing.condition,
    }

    initial_location = {
        'province': listing.province,
        'city': listing.city,
        'neighborhood': listing.neighborhood,
    }

    initial_attributes = {
        f'attribute_{item.attribute_id}': item.value
        for item in listing.attribute_values.all()
    }

    if request.method == 'POST':

        category_form = ListingCategoryForm(request.POST)

        category = (
            category_form.cleaned_data['category']
            if category_form.is_valid()
            else listing.category
        )

        details_form = ListingDetailsForm(request.POST)

        location_form = ListingLocationImageForm(
            request.POST,
            request.FILES
        )

        review_form = ListingReviewForm(request.POST)

        attributes_form = DynamicListingAttributesForm(
            request.POST,
            category=category
        )

        category_valid = category_form.is_valid()
        details_valid = details_form.is_valid()
        location_valid = location_form.is_valid()
        review_valid = review_form.is_valid()
        attributes_valid = attributes_form.is_valid()

        new_images = (
            location_form.cleaned_data.get('images', [])
            if location_valid else []
        )

        # تصاویر انتخاب‌شده برای حذف
        remove_ids = request.POST.getlist('remove_images')

        images_to_remove = listing.images.filter(
            id__in=remove_ids
        )

        print('REMOVE IDS:', remove_ids)
        print('IMAGES TO REMOVE:', images_to_remove.count())

        remaining_count = (
                listing.images.count() - images_to_remove.count()
        )

        if remaining_count + len(new_images) > 8:
            location_form.add_error(
                'images',
                'حداکثر ۸ تصویر می‌توانید برای آگهی داشته باشید.'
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

                    # آماده‌سازی ویژگی‌های اختصاصی همراه با مقادیر فارسی
                    attributes_data = []

                    attribute_values = listing.attribute_values.select_related(
                        'attribute'
                    ).prefetch_related(
                        'attribute__options'
                    )

                    for item in attribute_values:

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

                        attributes_data.append({
                            'attribute_id': item.attribute_id,
                            'attribute_name': attribute.name,
                            'value': value,
                            'display_value': display_value,
                        })

                    # ثبت اطلاعات قبلی آگهی قبل از ویرایش
                    previous_data = {
                        'title': listing.title,
                        'description': listing.description,
                        'category_id': listing.category_id,
                        'category_name': listing.category.name,

                        'transaction_type': listing.transaction_type,
                        'price': str(listing.price) if listing.price is not None else None,
                        'is_negotiable': listing.is_negotiable,
                        'condition': listing.condition,
                        'contact_method': listing.contact_method,

                        'province_id': listing.province_id,
                        'province_name': listing.province.name,

                        'city_id': listing.city_id,
                        'city_name': listing.city.name,
                        'attributes': attributes_data,

                        'neighborhood_id': listing.neighborhood_id,
                        'neighborhood_name': (
                            listing.neighborhood.name
                            if listing.neighborhood else None
                        ),

                        'images': [
                            {
                                'id': image.id,
                                'url': image.image.url,
                                'alt_text': image.alt_text,
                                'sort_order': image.sort_order,
                            }
                            for image in listing.images.all()
                        ],
                    }

                    ListingEditHistory.objects.create(
                        listing=listing,
                        edited_by=request.user,
                        previous_data=previous_data
                    )

                    listing.category = category
                    listing.title = data['title']
                    listing.description = data['description']
                    listing.contact_method = data['contact_method']
                    listing.transaction_type = data['transaction_type']

                    listing.price = (
                        data['price']
                        if data['transaction_type'] in ['sale', 'buy']
                        else None
                    )

                    listing.is_negotiable = data['is_negotiable']
                    listing.condition = data['condition']

                    listing.province = location['province']
                    listing.city = location['city']
                    listing.neighborhood = location['neighborhood']

                    # ارسال مجدد برای بررسی مدیر
                    old_status = listing.status
                    listing.status = Listing.Status.PENDING
                    listing.rejection_reason = ''

                    listing.full_clean()
                    listing.save()

                    if old_status != listing.status:
                        ListingStatusHistory.objects.create(
                            listing=listing,
                            changed_by=request.user,
                            old_status=old_status,
                            new_status=listing.status,
                            description='تغییر وضعیت به دلیل ویرایش آگهی توسط کاربر'
                        )

                    # حذف تصاویر انتخاب‌شده
                    images_to_remove.delete()

                    # افزودن تصاویر جدید
                    next_order = listing.images.count()

                    for index, image in enumerate(new_images):
                        listing_image = ListingImage(
                            listing=listing,
                            image=image,
                            sort_order=next_order + index
                        )
                        listing_image.full_clean()
                        listing_image.save()

                    # جایگزینی ویژگی‌های قبلی با مقادیر جدید
                    # جایگزینی ویژگی‌های قبلی با مقادیر جدید
                    listing.attribute_values.all().delete()

                    attribute_values = attributes_form.get_attribute_values()

                    for attribute_id, value in attribute_values.items():

                        attribute = CategoryAttribute.objects.get(
                            pk=attribute_id
                        )

                        if hasattr(value, 'isoformat'):
                            value = value.isoformat()

                        elif isinstance(value, Decimal):
                            value = str(value)

                        display_value = get_attribute_display_value(
                            attribute,
                            value
                        )

                        attribute_value = ListingAttributeValue(
                            listing=listing,
                            attribute=attribute,
                            value=value,
                            display_value=display_value
                        )

                        attribute_value.full_clean()
                        attribute_value.save()

                messages.success(
                    request,
                    'تغییرات آگهی ثبت شد و برای بررسی مجدد ارسال گردید.'
                )

                return redirect('my_listings')

            except ValidationError:
                messages.error(
                    request,
                    'اطلاعات واردشده معتبر نیست. لطفاً فرم را بررسی کنید.'
                )

    else:

        category_form = ListingCategoryForm(
            initial={'category': listing.category}
        )

        details_form = ListingDetailsForm(
            initial=initial_details
        )

        location_form = ListingLocationImageForm(
            initial=initial_location
        )

        review_form = ListingReviewForm()

        attributes_form = DynamicListingAttributesForm(
            category=listing.category,
            initial=initial_attributes
        )

    # ساخت مسیر کامل دسته‌بندی
    category_path = []
    current_category = listing.category

    while current_category:
        category_path.append(current_category.name)
        current_category = current_category.parent

    category_path.reverse()

    selected_category_path = ' > '.join(category_path)

    context = {
        'listing': listing,
        'category_form': category_form,
        'details_form': details_form,
        'location_form': location_form,
        'review_form': review_form,
        'attributes_form': attributes_form,
        'selected_category_id': listing.category_id,
        'selected_category_path': selected_category_path,

        'categories': list(
            Category.objects.filter(
                is_active=True
            ).values('id', 'name', 'parent_id')
        ),

        'provinces': list(
            Province.objects.filter(
                is_active=True
            ).values('id', 'name')
        ),

        'cities': list(
            City.objects.filter(
                is_active=True
            ).values('id', 'name', 'province_id')
        ),

        'neighborhoods': list(
            Neighborhood.objects.filter(
                is_active=True
            ).values('id', 'name', 'city_id')
        ),
    }

    return render(
        request,
        'create_listing.html',
        context
    )
@require_GET
def reverse_geocode(request):
    lat = request.GET.get('lat')
    lng = request.GET.get('lng')

    if not lat or not lng:
        return JsonResponse({
            'status': 'ERROR',
            'message': 'مختصات ارسال نشده است.'
        }, status=400)

    try:
        response = requests.get(
            'https://api.neshan.org/v5/reverse',
            params={
                'lat': lat,
                'lng': lng,
            },
            headers={
                'Api-Key': settings.NESHAN_SERVICE_KEY
            },
            timeout=10
        )

        response.raise_for_status()
        return JsonResponse(response.json())

    except requests.RequestException:
        return JsonResponse({
            'status': 'ERROR',
            'message': 'ارتباط با سرویس نشان برقرار نشد.'
        }, status=502)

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

    similar_listings = similar_categories.exclude(
        pk=listing.pk
    ).select_related(
        'category',
        'city',
        'province'
    ).prefetch_related(
        'images'
    ).order_by(
        '-published_at'
    )[:12]
    # similar_listings = Listing.objects.all()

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

    print('LISTING DISPLAY CODE:', listing.display_code)
    return render(request, 'listing_detail.html', {
        'listing': listing,
        'similar_listings': similar_listings,
        'gallery_images': gallery_images,
        'user_note': user_note,
        'is_vehicle': is_vehicle,
        'category_breadcrumb': category_breadcrumb,
        'report_reasons': Report.REASON_CHOICES,
        'neshan_web_key': settings.NESHAN_WEB_KEY,
    })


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

        'archived_count': listings.filter(
            status=Listing.Status.ARCHIVED
        ).count(),

        'unpublished_count': listings.filter(
            status=Listing.Status.UNPUBLISHED
        ).count(),

        'expired_count': listings.filter(
            status=Listing.Status.EXPIRED
        ).count(),
    }

    return render(request, 'my_listings.html', context)


@login_required
@require_POST
def archive_listing(request, pk):
    listing = get_object_or_404(
        Listing,
        pk=pk,
        seller=request.user,
        status=Listing.Status.PUBLISHED
    )

    old_status = listing.status

    listing.status = Listing.Status.ARCHIVED
    listing.save(update_fields=['status', 'updated_at'])

    ListingStatusHistory.objects.create(
        listing=listing,
        changed_by=request.user,
        old_status=old_status,
        new_status=Listing.Status.ARCHIVED,
        description='آگهی توسط صاحب آگهی بایگانی شد.'
    )

    messages.success(request, 'آگهی با موفقیت بایگانی شد.')

    return redirect('my_listings')


@login_required
@require_POST
def restore_listing(request, pk):
    listing = get_object_or_404(
        Listing,
        pk=pk,
        seller=request.user,
        status=Listing.Status.ARCHIVED
    )

    old_status = listing.status

    listing.status = Listing.Status.PENDING
    listing.save(update_fields=['status', 'updated_at'])

    ListingStatusHistory.objects.create(
        listing=listing,
        changed_by=request.user,
        old_status=old_status,
        new_status=Listing.Status.PENDING,
        description='آگهی توسط صاحب آگهی از بایگانی خارج شد و برای بررسی مجدد ارسال شد.'
    )

    messages.success(
        request,
        'آگهی از بایگانی خارج شد و برای تأیید مجدد مدیر ارسال شد.'
    )

    return redirect('my_listings')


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
