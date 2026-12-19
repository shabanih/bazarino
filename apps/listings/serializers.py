from rest_framework import serializers

from .models import Listing, ListingImage, ListingAttributeValue
from apps.categories.models import CategoryAttribute
from decimal import Decimal, InvalidOperation
from datetime import date


class ListingImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ListingImage
        fields = [
            'id',
            'image',
            'alt_text',
            'sort_order',
            'created_at',
        ]
        read_only_fields = ['id', 'created_at']


class ListingAttributeValueSerializer(serializers.ModelSerializer):
    attribute_name = serializers.CharField(
        source='attribute.name',
        read_only=True
    )

    class Meta:
        model = ListingAttributeValue
        fields = [
            'id',
            'attribute',
            'attribute_name',
            'value',
        ]
        read_only_fields = ['id', 'attribute_name']

    def validate_attribute(self, attribute):
        listing = self.context.get('listing')

        if listing and attribute.category_id != listing.category_id:
            raise serializers.ValidationError(
                'این ویژگی متعلق به دسته‌بندی آگهی نیست.'
            )

        if not attribute.is_active:
            raise serializers.ValidationError(
                'این ویژگی غیرفعال است.'
            )

        return attribute


class ListingSerializer(serializers.ModelSerializer):
    images = ListingImageSerializer(many=True, read_only=True)

    attribute_values = ListingAttributeValueSerializer(
        many=True,
        read_only=True
    )

    class Meta:
        model = Listing
        fields = [
            'id',
            'seller',
            'category',
            'title',
            'description',
            'transaction_type',
            'price',
            'is_negotiable',
            'condition',
            'province',
            'city',
            'neighborhood',
            'status',
            'rejection_reason',
            'view_count',
            'expires_at',
            'published_at',
            'created_at',
            'updated_at',
            'images',
            'attribute_values',
        ]

        read_only_fields = [
            'id',
            'seller',
            'status',
            'rejection_reason',
            'view_count',
            'published_at',
            'created_at',
            'updated_at',
        ]

    def validate_category(self, category):
        if not category.is_active:
            raise serializers.ValidationError(
                'این دسته‌بندی فعال نیست.'
            )
        return category

    def validate(self, attrs):
        transaction_type = attrs.get(
            'transaction_type',
            getattr(self.instance, 'transaction_type', Listing.TransactionType.SALE)
        )

        price = attrs.get(
            'price',
            getattr(self.instance, 'price', None)
        )

        if transaction_type == Listing.TransactionType.FREE:
            if price not in (None, 0):
                raise serializers.ValidationError({
                    'price': 'برای آگهی رایگان نباید قیمت ثبت شود.'
                })

        elif price is None or price <= 0:
            raise serializers.ValidationError({
                'price': 'برای آگهی فروش، قیمت باید بیشتر از صفر باشد.'
            })

        province = attrs.get(
            'province',
            getattr(self.instance, 'province', None)
        )

        city = attrs.get(
            'city',
            getattr(self.instance, 'city', None)
        )

        neighborhood = attrs.get(
            'neighborhood',
            getattr(self.instance, 'neighborhood', None)
        )

        if city and province and city.province_id != province.id:
            raise serializers.ValidationError({
                'city': 'شهر انتخاب‌شده متعلق به استان نیست.'
            })

        if neighborhood and city and neighborhood.city_id != city.id:
            raise serializers.ValidationError({
                'neighborhood': 'محله انتخاب‌شده متعلق به شهر نیست.'
            })

        return attrs


class ListingImageCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ListingImage
        fields = [
            'id',
            'listing',
            'image',
            'alt_text',
            'sort_order',
            'created_at',
        ]
        read_only_fields = [
            'id',
            'created_at',
        ]

    def validate_listing(self, listing):
        request = self.context.get('request')

        if listing.seller_id != request.user.id:
            raise serializers.ValidationError(
                'شما اجازه افزودن تصویر به این آگهی را ندارید.'
            )

        if listing.status not in [
            Listing.Status.DRAFT,
            Listing.Status.REJECTED,
        ]:
            raise serializers.ValidationError(
                'امکان افزودن تصویر به این آگهی وجود ندارد.'
            )

        return listing

    def validate_image(self, image):
        if image.size > 5 * 1024 * 1024:
            raise serializers.ValidationError(
                'حجم تصویر نباید بیشتر از ۵ مگابایت باشد.'
            )

        allowed_extensions = ['jpg', 'jpeg', 'png', 'webp']
        extension = image.name.rsplit('.', 1)[-1].lower()

        if extension not in allowed_extensions:
            raise serializers.ValidationError(
                'فرمت تصویر باید JPG، PNG یا WebP باشد.'
            )

        return image

    def validate(self, attrs):
        listing = attrs.get('listing')

        if listing:
            image_count = listing.images.count()

            if image_count >= 10:
                raise serializers.ValidationError({
                    'listing': 'هر آگهی حداکثر می‌تواند ۱۰ تصویر داشته باشد.'
                })

        return attrs


class ListingImageOrderSerializer(serializers.ModelSerializer):
    class Meta:
        model = ListingImage
        fields = [
            'id',
            'sort_order',
        ]

    def validate_sort_order(self, value):
        if value < 0:
            raise serializers.ValidationError(
                'ترتیب تصویر نمی‌تواند منفی باشد.'
            )

        return value


class ListingAttributeValueCreateSerializer(serializers.ModelSerializer):
    attribute_name = serializers.CharField(
        source='attribute.name',
        read_only=True
    )

    class Meta:
        model = ListingAttributeValue
        fields = [
            'id',
            'listing',
            'attribute',
            'attribute_name',
            'value',
        ]
        read_only_fields = ['id', 'attribute_name']

    def validate(self, attrs):
        listing = attrs.get('listing')
        attribute = attrs.get('attribute')

        if listing.seller_id != self.context['request'].user.id:
            raise serializers.ValidationError({
                'listing': 'شما اجازه ویرایش این آگهی را ندارید.'
            })

        if listing.status not in [
            Listing.Status.DRAFT,
            Listing.Status.REJECTED,
        ]:
            raise serializers.ValidationError({
                'listing': 'ثبت ویژگی برای این آگهی مجاز نیست.'
            })

        if not attribute.is_active:
            raise serializers.ValidationError({
                'attribute': 'این ویژگی غیرفعال است.'
            })

        if attribute.category_id != listing.category_id:
            raise serializers.ValidationError({
                'attribute': 'این ویژگی متعلق به دسته‌بندی آگهی نیست.'
            })

        # اعتبارسنجی گزینه‌های ویژگی‌های انتخابی
        if attribute.field_type == 'select':
            valid_values = set(
                attribute.options.values_list('value', flat=True)
            )

            if attrs['value'] not in valid_values:
                raise serializers.ValidationError({
                    'value': 'گزینه انتخاب‌شده برای این ویژگی معتبر نیست.'
                })

        elif attribute.field_type == 'multiselect':
            selected_values = attrs['value']

            if not isinstance(selected_values, list):
                raise serializers.ValidationError({
                    'value': 'مقدار این ویژگی باید به‌صورت آرایه ارسال شود.'
                })

            valid_values = set(
                attribute.options.values_list('value', flat=True)
            )

            invalid_values = [
                item for item in selected_values
                if item not in valid_values
            ]

            if invalid_values:
                raise serializers.ValidationError({
                    'value': f'گزینه‌های نامعتبر: {", ".join(map(str, invalid_values))}'
                })

            if len(selected_values) != len(set(selected_values)):
                raise serializers.ValidationError({
                    'value': 'گزینه تکراری مجاز نیست.'
                })

        # اعتبارسنجی ویژگی‌های عددی
        if attribute.field_type == 'number':
            try:
                numeric_value = Decimal(str(attrs['value']))

                if not numeric_value.is_finite():
                    raise InvalidOperation

            except (InvalidOperation, ValueError, TypeError):
                raise serializers.ValidationError({
                    'value': 'مقدار این ویژگی باید یک عدد معتبر باشد.'
                })
        # اعتبارسنجی ویژگی‌های بله / خیر
        if attribute.field_type == 'boolean':
            if not isinstance(attrs['value'], bool):
                raise serializers.ValidationError({
                    'value': 'مقدار این ویژگی باید true یا false باشد.'
                })

        # اعتبارسنجی ویژگی‌های تاریخ
        if attribute.field_type == 'date':
            try:
                date_value = date.fromisoformat(str(attrs['value']))

                if date_value.isoformat() != attrs['value']:
                    raise ValueError

            except (ValueError, TypeError):
                raise serializers.ValidationError({
                    'value': 'تاریخ باید با قالب YYYY-MM-DD وارد شود.'
                })

        return attrs
