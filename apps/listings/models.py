from django.conf import settings
from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone


class Listing(models.Model):
    class Condition(models.TextChoices):
        NEW = 'new', 'نو'
        USED = 'used', 'کارکرده'
        REFURBISHED = 'refurbished', 'بازسازی‌شده'

    class TransactionType(models.TextChoices):
        SALE = 'sale', 'فروش'
        FREE = 'free', 'رایگان'
        BUY = 'buy', 'خرید'

    class ContactMethod(models.TextChoices):
        CHAT = 'chat', 'گفت‌وگو در چت'
        PHONE = 'phone', '  تماس تلفنی'
        BOTH = 'both', 'چت و تماس تلفنی'

    class Status(models.TextChoices):
        DRAFT = 'draft', 'پیش‌نویس'
        PENDING = 'pending', 'در انتظار تأیید'
        PUBLISHED = 'published', 'منتشرشده'
        REJECTED = 'rejected', 'ردشده'
        ARCHIVED = 'archived', 'بایگانی‌شده'
        EXPIRED = 'expired', 'منقضی‌شده'
        UNPUBLISHED = 'unpublished', 'لغو انتشار'

    seller = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='listings',
        verbose_name='فروشنده'
    )

    category = models.ForeignKey(
        'categories.Category',
        on_delete=models.PROTECT,
        related_name='listings',
        verbose_name='دسته‌بندی'
    )

    title = models.CharField(
        max_length=200,
        verbose_name='عنوان آگهی'
    )

    description = models.TextField(
        verbose_name='توضیحات آگهی'
    )
    contact_method = models.CharField(
        max_length=10,
        choices=ContactMethod.choices,
        default=ContactMethod.CHAT,
        verbose_name='روش ارتباط با فروشنده'
    )

    transaction_type = models.CharField(
        max_length=10,
        choices=TransactionType.choices,
        default=TransactionType.SALE,
        verbose_name='نوع معامله'
    )

    price = models.DecimalField(
        max_digits=15,
        decimal_places=0,
        null=True,
        blank=True,
        verbose_name='قیمت (تومان)'
    )

    is_negotiable = models.BooleanField(
        default=False,
        verbose_name='قیمت توافقی'
    )

    condition = models.CharField(
        max_length=20,
        choices=Condition.choices,
        default=Condition.NEW,
        verbose_name='وضعیت کالا'
    )

    province = models.ForeignKey(
        'locations.Province',
        on_delete=models.PROTECT,
        related_name='listings',
        verbose_name='استان'
    )

    city = models.ForeignKey(
        'locations.City',
        on_delete=models.PROTECT,
        related_name='listings',
        verbose_name='شهر'
    )

    neighborhood = models.ForeignKey(
        'locations.Neighborhood',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='listings',
        verbose_name='محله'
    )
    latitude = models.DecimalField(
        max_digits=10,
        decimal_places=7,
        null=True,
        blank=True,
        verbose_name='عرض جغرافیایی'
    )

    longitude = models.DecimalField(
        max_digits=10,
        decimal_places=7,
        null=True,
        blank=True,
        verbose_name='طول جغرافیایی'
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        verbose_name='وضعیت انتشار'
    )

    rejection_reason = models.TextField(
        blank=True,
        verbose_name='دلیل رد آگهی'
    )
    unpublish_reason = models.TextField(
        blank=True,
        verbose_name='دلیل لغو انتشار'
    )

    view_count = models.PositiveIntegerField(
        default=0,
        verbose_name='تعداد بازدید'
    )

    expires_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='تاریخ انقضا'
    )

    published_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='تاریخ انتشار'
    )
    featured_listings = models.BooleanField(
        default=False,
        verbose_name='آگهی ویژه'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='تاریخ ثبت'
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='آخرین ویرایش'
    )

    @property
    def display_code(self):
        return f'NA94503{self.pk:02d}'

    class Meta:
        verbose_name = 'آگهی'
        verbose_name_plural = 'آگهی‌ها'
        ordering = ['-created_at']
        indexes = [
            models.Index(
                fields=['status', 'created_at'],
                name='listing_status_created_idx'
            ),
            models.Index(
                fields=['category', 'status'],
                name='listing_category_status_idx'
            ),
            models.Index(
                fields=['city', 'status'],
                name='listing_city_status_idx'
            ),
        ]

    def clean(self):
        super().clean()

        if self.transaction_type == self.TransactionType.FREE:
            if self.price not in (None, 0):
                raise ValidationError({
                    'price': 'برای آگهی رایگان نباید قیمت ثبت شود.'
                })

            elif not self.is_negotiable and (
                    self.price is None or self.price <= 0
            ):
                raise ValidationError({
                    'price': 'برای آگهی فروش، قیمت باید بیشتر از صفر باشد.'
                })

        if self.city_id and self.province_id:
            if self.city.province_id != self.province_id:
                raise ValidationError({
                    'city': 'شهر انتخاب‌شده متعلق به استان انتخاب‌شده نیست.'
                })

        if self.neighborhood_id and self.city_id:
            if self.neighborhood.city_id != self.city_id:
                raise ValidationError({
                    'neighborhood': 'محله انتخاب‌شده متعلق به شهر انتخاب‌شده نیست.'
                })

        if self.expires_at and self.expires_at <= timezone.now():
            raise ValidationError({
                'expires_at': 'تاریخ انقضای آگهی باید در آینده باشد.'
            })

    def __str__(self):
        return self.title


class ListingPromotionPrice(models.Model):
    class PromotionType(models.TextChoices):
        FEATURED = 'featured', 'آگهی ویژه'
        PINNED = 'pinned', 'آگهی سنجاق‌شده'

    promotion_type = models.CharField(
        max_length=20,
        choices=PromotionType.choices,
        unique=True,
        verbose_name='نوع ارتقا'
    )

    daily_price = models.PositiveBigIntegerField(
        verbose_name='قیمت هر روز (تومان)'
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name='فعال'
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='آخرین تغییر'
    )

    class Meta:
        verbose_name = 'تعرفه ارتقای آگهی'
        verbose_name_plural = 'تعرفه‌های ارتقای آگهی'

    def __str__(self):
        return f'{self.get_promotion_type_display()} - {self.daily_price:,} تومان'


class ListingPromotion(models.Model):
    class PromotionType(models.TextChoices):
        FEATURED = 'featured', 'آگهی ویژه'
        PINNED = 'pinned', 'آگهی سنجاق‌شده'

    class PaymentStatus(models.TextChoices):
        PENDING = 'pending', 'در انتظار پرداخت'
        PAID = 'paid', 'پرداخت موفق'
        FAILED = 'failed', 'پرداخت ناموفق'
        REFUNDED = 'refunded', 'مستردشده'

    listing = models.ForeignKey(
        'Listing',
        on_delete=models.PROTECT,
        related_name='promotions',
        verbose_name='آگهی'
    )

    promotion_type = models.CharField(
        max_length=20,
        choices=PromotionType.choices,
        verbose_name='نوع ارتقا'
    )

    duration_days = models.PositiveSmallIntegerField(
        verbose_name='مدت (روز)'
    )

    amount = models.PositiveBigIntegerField(
        verbose_name='مبلغ پرداختی (تومان)'
    )

    payment_status = models.CharField(
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.PENDING,
        verbose_name='وضعیت پرداخت'
    )

    start_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='شروع ارتقا'
    )

    expires_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='پایان ارتقا'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='تاریخ سفارش'
    )

    class Meta:
        verbose_name = 'سفارش ارتقای آگهی'
        verbose_name_plural = 'سفارش‌های ارتقای آگهی'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.listing.title} - {self.get_promotion_type_display()}'


class ListingImage(models.Model):
    listing = models.ForeignKey(
        Listing,
        on_delete=models.CASCADE,
        related_name='images',
        verbose_name='آگهی'
    )

    image = models.ImageField(
        upload_to='listings/%Y/%m/',
        verbose_name='تصویر'
    )

    alt_text = models.CharField(
        max_length=200,
        blank=True,
        verbose_name='توضیح تصویر'
    )

    sort_order = models.PositiveIntegerField(
        default=0,
        verbose_name='ترتیب نمایش'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='تاریخ ثبت'
    )

    class Meta:
        verbose_name = 'تصویر آگهی'
        verbose_name_plural = 'تصاویر آگهی'
        ordering = ['sort_order', 'id']

    def __str__(self):
        return f'تصویر آگهی: {self.listing.title}'


class ListingAttributeValue(models.Model):
    listing = models.ForeignKey(
        Listing,
        on_delete=models.CASCADE,
        related_name='attribute_values',
        verbose_name='آگهی'
    )

    attribute = models.ForeignKey(
        'categories.CategoryAttribute',
        on_delete=models.PROTECT,
        related_name='listing_values',
        verbose_name='ویژگی'
    )

    # مقدار می‌تواند متن، عدد، تاریخ، بولی یا فهرستی از گزینه‌ها باشد.
    value = models.JSONField(
        verbose_name='مقدار ویژگی'
    )
    display_value = models.JSONField(
        null=True,
        blank=True,
        verbose_name='مقدار نمایشی در زمان ثبت'
    )

    class Meta:
        verbose_name = 'مقدار ویژگی آگهی'
        verbose_name_plural = 'مقادیر ویژگی‌های آگهی'
        constraints = [
            models.UniqueConstraint(
                fields=['listing', 'attribute'],
                name='unique_attribute_value_per_listing'
            )
        ]

    def clean(self):
        super().clean()

        if self.listing_id and self.attribute_id:

            current_category = self.listing.category

            valid_category_ids = []

            while current_category:
                valid_category_ids.append(current_category.id)
                current_category = current_category.parent

            if self.attribute.category_id not in valid_category_ids:
                raise ValidationError(
                    'این ویژگی متعلق به دسته‌بندی آگهی یا دسته‌بندی والد آن نیست.'
                )

    def __str__(self):
        return f'{self.listing.title} - {self.attribute.name}'


class RecentListingView(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='recent_listing_views',
        verbose_name='کاربر'
    )

    listing = models.ForeignKey(
        'listings.Listing',
        on_delete=models.CASCADE,
        related_name='recent_views',
        verbose_name='آگهی'
    )

    viewed_at = models.DateTimeField(
        auto_now=True,
        verbose_name='آخرین بازدید'
    )

    class Meta:
        verbose_name = 'بازدید اخیر'
        verbose_name_plural = 'بازدیدهای اخیر'
        ordering = ['-viewed_at']

        constraints = [
            models.UniqueConstraint(
                fields=['user', 'listing'],
                name='unique_user_recent_listing_view'
            )
        ]

    def __str__(self):
        return f'{self.user} - {self.listing.title}'


class ListingEditHistory(models.Model):
    listing = models.ForeignKey(
        Listing,
        on_delete=models.CASCADE,
        related_name='edit_histories'
    )

    edited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='listing_edits'
    )

    previous_data = models.JSONField(
        verbose_name='اطلاعات قبل از ویرایش'
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'تاریخچه ویرایش آگهی'
        verbose_name_plural = 'تاریخچه ویرایش آگهی‌ها'

    def __str__(self):
        return f'ویرایش آگهی {self.listing_id}'


class ListingAdminLog(models.Model):
    class Action(models.TextChoices):
        PUBLISHED = 'published', 'انتشار آگهی'
        UNPUBLISHED = 'unpublished', 'لغو انتشار'
        REJECTED = 'rejected', 'رد آگهی'
        ARCHIVED = 'archived', 'بایگانی آگهی'
        RESTORED = 'restored', 'بازگردانی از بایگانی'

    listing = models.ForeignKey(
        Listing,
        on_delete=models.CASCADE,
        related_name='admin_logs',
        verbose_name='آگهی'
    )

    admin = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='listing_admin_logs',
        verbose_name='مدیر'
    )

    action = models.CharField(
        max_length=20,
        choices=Action.choices,
        verbose_name='عملیات'
    )

    reason = models.TextField(
        blank=True,
        verbose_name='دلیل عملیات'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='تاریخ عملیات'
    )

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'تاریخچه عملیات مدیر'
        verbose_name_plural = 'تاریخچه عملیات مدیران'

    def __str__(self):
        return f'{self.get_action_display()} - آگهی {self.listing_id}'


class ListingStatusHistory(models.Model):
    listing = models.ForeignKey(
        Listing,
        on_delete=models.CASCADE,
        related_name='status_histories',
        verbose_name='آگهی'
    )

    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='listing_status_changes',
        verbose_name='تغییردهنده'
    )

    old_status = models.CharField(
        max_length=20,
        choices=Listing.Status.choices,
        verbose_name='وضعیت قبلی'
    )

    new_status = models.CharField(
        max_length=20,
        choices=Listing.Status.choices,
        verbose_name='وضعیت جدید'
    )

    description = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='توضیحات'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='تاریخ تغییر'
    )

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'تاریخچه تغییر وضعیت آگهی'
        verbose_name_plural = 'تاریخچه تغییر وضعیت آگهی‌ها'

    def __str__(self):
        return f'آگهی {self.listing_id}: {self.old_status} → {self.new_status}'
