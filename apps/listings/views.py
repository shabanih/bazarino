from decimal import Decimal, InvalidOperation
from django.db.models.expressions import RawSQL
from django.db import models
from django.db.models import F, DecimalField, Func, Value, Prefetch
from django.db.models.functions import Cast
from rest_framework import generics, permissions, parsers
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from .models import Listing, ListingAttributeValue, ListingImage
from .serializers import (
    ListingSerializer,
    ListingImageCreateSerializer,
    ListingAttributeValueCreateSerializer, ListingImageOrderSerializer,
)
from ..categories.models import CategoryAttribute


class ListingListCreateView(generics.ListCreateAPIView):
    serializer_class = ListingSerializer

    def get_permissions(self):
        if self.request.method == 'GET':
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        queryset = Listing.objects.select_related(
            'seller',
            'category',
            'province',
            'city',
            'neighborhood',
        ).prefetch_related(
            'images',
            'attribute_values__attribute',
        )

        if self.request.method == 'GET':
            queryset = queryset.filter(
                status=Listing.Status.PUBLISHED
            )

            # فیلترهای موقعیت و دسته‌بندی
            category_id = self.request.query_params.get('category')
            city_id = self.request.query_params.get('city')
            neighborhood_id = self.request.query_params.get('neighborhood')
            province_id = self.request.query_params.get('province')

            if category_id:
                queryset = queryset.filter(category_id=category_id)

            if city_id:
                queryset = queryset.filter(city_id=city_id)

            if neighborhood_id:
                queryset = queryset.filter(neighborhood_id=neighborhood_id)

            if province_id:
                queryset = queryset.filter(province_id=province_id)

            # فیلتر قیمت
            min_price = self.request.query_params.get('min_price')
            max_price = self.request.query_params.get('max_price')

            if min_price:
                queryset = queryset.filter(price__gte=min_price)

            if max_price:
                queryset = queryset.filter(price__lte=max_price)

            # فیلتر توافقی بودن قیمت
            is_negotiable = self.request.query_params.get('is_negotiable')

            if is_negotiable in ['true', 'false']:
                queryset = queryset.filter(
                    is_negotiable=(is_negotiable == 'true')
                )

            # فیلتر دقیق ویژگی‌های غیرعددی
            for key, value in self.request.query_params.items():
                if (
                    not key.startswith('attribute_')
                    or not value
                    or ',' in value
                ):
                    continue

                attribute_id = key.replace('attribute_', '')

                if not attribute_id.isdigit():
                    continue

                attribute = CategoryAttribute.objects.filter(
                    id=int(attribute_id),
                    is_active=True,
                ).first()

                if not attribute:
                    continue

                # ویژگی‌های عددی در بخش جداگانه فیلتر می‌شوند.
                if attribute.field_type == 'number':
                    continue

                # ویژگی‌های چندانتخابی در بخش جداگانه فیلتر می‌شوند.
                if attribute.field_type == 'multiselect':
                    continue

                queryset = queryset.filter(
                    attribute_values__attribute_id=int(attribute_id),
                    attribute_values__attribute__is_active=True,
                    attribute_values__value=value,
                ).distinct()

            # فیلتر دقیق و بازه‌ای ویژگی‌های عددی
            numeric_filters = {}

            for key, value in self.request.query_params.items():
                if not value:
                    continue

                # فیلتر مقدار دقیق مثل attribute_14=256
                if (
                    key.startswith('attribute_')
                    and key.replace('attribute_', '').isdigit()
                ):
                    attribute_id = int(
                        key.replace('attribute_', '')
                    )

                    is_number = CategoryAttribute.objects.filter(
                        id=attribute_id,
                        field_type='number',
                        is_active=True,
                    ).exists()

                    if not is_number:
                        continue

                    try:
                        numeric_value = Decimal(value)
                    except (InvalidOperation, TypeError, ValueError):
                        raise ValidationError({
                            key: 'مقدار فیلتر باید عددی باشد.'
                        })

                    if not numeric_value.is_finite():
                        raise ValidationError({
                            key: 'مقدار فیلتر معتبر نیست.'
                        })

                    numeric_filters.setdefault(
                        attribute_id, {}
                    )['exact'] = numeric_value

                    continue

                # فیلتر حداقل و حداکثر
                if key.endswith('_min') or key.endswith('_max'):
                    attribute_key = key.rsplit('_', 1)[0]

                    if not attribute_key.startswith('attribute_'):
                        continue

                    attribute_id = attribute_key.replace(
                        'attribute_', ''
                    )

                    if not attribute_id.isdigit():
                        continue

                    attribute_id = int(attribute_id)

                    is_number = CategoryAttribute.objects.filter(
                        id=attribute_id,
                        field_type='number',
                        is_active=True,
                    ).exists()

                    if not is_number:
                        continue

                    try:
                        numeric_value = Decimal(value)
                    except (InvalidOperation, TypeError, ValueError):
                        raise ValidationError({
                            key: 'مقدار فیلتر باید عددی باشد.'
                        })

                    if not numeric_value.is_finite():
                        raise ValidationError({
                            key: 'مقدار فیلتر معتبر نیست.'
                        })

                    limit_type = key.rsplit('_', 1)[1]

                    numeric_filters.setdefault(
                        attribute_id, {}
                    )[limit_type] = numeric_value

            # اعتبارسنجی بازه‌های عددی
            for attribute_id, limits in numeric_filters.items():
                if (
                    'min' in limits
                    and 'max' in limits
                    and limits['min'] > limits['max']
                ):
                    raise ValidationError({
                        f'attribute_{attribute_id}': (
                            'حداقل مقدار نمی‌تواند از حداکثر مقدار بیشتر باشد.'
                        )
                    })

            # اعمال فیلترهای عددی
            for attribute_id, limits in numeric_filters.items():
                queryset = queryset.filter(
                    attribute_values__attribute_id=attribute_id,
                    attribute_values__attribute__is_active=True,
                    attribute_values__attribute__field_type='number',
                )

                queryset = queryset.annotate(
                    numeric_attribute_value=Cast(
                        Func(
                            F('attribute_values__value'),
                            Value('$'),
                            function='JSON_EXTRACT',
                            output_field=models.CharField(),
                        ),
                        DecimalField(
                            max_digits=20,
                            decimal_places=4
                        )
                    )
                )

                if 'exact' in limits:
                    queryset = queryset.filter(
                        numeric_attribute_value=limits['exact']
                    )

                if 'min' in limits:
                    queryset = queryset.filter(
                        numeric_attribute_value__gte=limits['min']
                    )

                if 'max' in limits:
                    queryset = queryset.filter(
                        numeric_attribute_value__lte=limits['max']
                    )

                queryset = queryset.distinct()

            # فیلتر ویژگی‌های چندانتخابی
            for key, value in self.request.query_params.items():
                if not key.startswith('attribute_') or not value:
                    continue

                attribute_id = key.replace('attribute_', '')

                if not attribute_id.isdigit():
                    continue

                attribute_id = int(attribute_id)

                is_multiselect = CategoryAttribute.objects.filter(
                    id=attribute_id,
                    field_type='multiselect',
                    is_active=True,
                    is_filterable=True,
                ).exists()

                if not is_multiselect:
                    continue

                selected_values = [
                    item.strip()
                    for item in value.split(',')
                    if item.strip()
                ]

                if not selected_values:
                    continue

                listing_table = Listing._meta.db_table
                value_table = ListingAttributeValue._meta.db_table

                attribute_table = (
                    ListingAttributeValue._meta
                    .get_field('attribute')
                    .related_model._meta.db_table
                )

                placeholders = ', '.join(
                    ['%s'] * len(selected_values)
                )

                sql = f"""
                    EXISTS (
                        SELECT 1
                        FROM {value_table} AS lav
                        INNER JOIN {attribute_table} AS ca
                            ON ca.id = lav.attribute_id
                        CROSS JOIN json_each(lav.value) AS je
                        WHERE lav.listing_id = {listing_table}.id
                            AND lav.attribute_id = %s
                            AND ca.is_active = 1
                            AND ca.is_filterable = 1
                            AND ca.field_type = %s
                            AND je.value IN ({placeholders})
                    )
                """

                queryset = queryset.extra(
                    where=[sql],
                    params=[
                        attribute_id,
                        'multiselect',
                        *selected_values,
                    ],
                ).distinct()

            # فیلتر وضعیت کالا
            condition = self.request.query_params.get('condition')

            if condition in [
                Listing.Condition.NEW,
                Listing.Condition.USED,
                Listing.Condition.REFURBISHED,
            ]:
                queryset = queryset.filter(
                    condition=condition
                )

            # فیلتر نوع معامله
            transaction_type = self.request.query_params.get(
                'transaction_type'
            )

            if transaction_type in [
                Listing.TransactionType.SALE,
                Listing.TransactionType.FREE,
            ]:
                queryset = queryset.filter(
                    transaction_type=transaction_type
                )

            # جستجوی عنوان و توضیحات
            search = self.request.query_params.get('search')

            if search:
                queryset = queryset.filter(
                    models.Q(title__icontains=search)
                    | models.Q(description__icontains=search)
                )

            # مرتب‌سازی
            ordering = self.request.query_params.get('ordering')

            if ordering == 'price':
                queryset = queryset.order_by(
                    'price', '-created_at'
                )

            elif ordering == '-price':
                queryset = queryset.order_by(
                    '-price', '-created_at'
                )

            elif ordering == 'oldest':
                queryset = queryset.order_by('created_at')

            else:
                queryset = queryset.order_by('-created_at')

            return queryset

        return queryset.filter(
            seller=self.request.user
        )

    def perform_create(self, serializer):
        serializer.save(seller=self.request.user)


class ListingDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ListingSerializer

    def get_permissions(self):
        if self.request.method == 'GET':
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        return Listing.objects.select_related(
            'seller',
            'category',
            'province',
            'city',
            'neighborhood',
        ).prefetch_related(
            Prefetch(
                'images',
                queryset=ListingImage.objects.order_by('sort_order', 'id')
            ),
            'attribute_values__attribute',
        )

    def get_object(self):
        listing = super().get_object()

        if listing.status == Listing.Status.PUBLISHED:
            return listing

        if (
            self.request.user.is_authenticated
            and listing.seller_id == self.request.user.id
        ):
            return listing

        raise PermissionDenied(
            'شما اجازه دسترسی به این آگهی را ندارید.'
        )

    def perform_update(self, serializer):
        listing = serializer.instance

        if listing.seller_id != self.request.user.id:
            raise PermissionDenied(
                'شما اجازه ویرایش این آگهی را ندارید.'
            )

        if listing.status not in [
            Listing.Status.DRAFT,
            Listing.Status.REJECTED,
        ]:
            raise ValidationError(
                'فقط آگهی‌های پیش‌نویس یا ردشده قابل ویرایش هستند.'
            )

        serializer.save()

    def perform_destroy(self, instance):
        if instance.seller_id != self.request.user.id:
            raise PermissionDenied(
                'شما اجازه حذف این آگهی را ندارید.'
            )

        instance.status = Listing.Status.ARCHIVED
        instance.save(update_fields=['status', 'updated_at'])

    def retrieve(self, request, *args, **kwargs):
        response = super().retrieve(request, *args, **kwargs)

        listing_id = self.kwargs.get('pk')

        Listing.objects.filter(
            pk=listing_id,
            status=Listing.Status.PUBLISHED
        ).update(
            view_count=F('view_count') + 1
        )

        return response


class SubmitListingView(generics.GenericAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = ListingSerializer

    def post(self, request, *args, **kwargs):
        listing = Listing.objects.filter(
            pk=kwargs['pk'],
            seller=request.user,
        ).first()

        if not listing:
            raise ValidationError(
                'آگهی موردنظر پیدا نشد.'
            )

        if listing.status not in [
            Listing.Status.DRAFT,
            Listing.Status.REJECTED,
        ]:
            raise ValidationError(
                'این آگهی در وضعیت فعلی قابل ارسال برای بررسی نیست.'
            )

        required_attributes = listing.category.attributes.filter(
            is_required=True,
            is_active=True,
        )

        missing_attributes = []

        for attribute in required_attributes:
            attribute_value = listing.attribute_values.filter(
                attribute=attribute
            ).first()

            if not attribute_value:
                missing_attributes.append(attribute.name)
                continue

            value = attribute_value.value

            if value is None or value == '' or value == []:
                missing_attributes.append(attribute.name)

        if missing_attributes:
            raise ValidationError({
                'missing_attributes': (
                    'ویژگی‌های الزامی تکمیل نشده‌اند: '
                    + '، '.join(missing_attributes)
                )
            })

        listing.status = Listing.Status.PENDING
        listing.rejection_reason = ''
        listing.save(update_fields=[
            'status',
            'rejection_reason',
            'updated_at',
        ])

        return Response(
            ListingSerializer(
                listing,
                context=self.get_serializer_context()
            ).data
        )


class ListingImageCreateView(generics.CreateAPIView):
    serializer_class = ListingImageCreateSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [
        parsers.MultiPartParser,
        parsers.FormParser,
    ]

    def get_queryset(self):
        return Listing.objects.all()



class ListingImageDeleteView(generics.DestroyAPIView):
    serializer_class = ListingImageCreateSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return ListingImage.objects.filter(
            listing__seller=self.request.user,
            listing__status__in=[
                Listing.Status.DRAFT,
                Listing.Status.REJECTED,
            ],
        )

class ListingImageOrderUpdateView(generics.UpdateAPIView):
    serializer_class = ListingImageOrderSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ['patch', 'options']

    def get_queryset(self):
        return ListingImage.objects.filter(
            listing__seller=self.request.user,
            listing__status__in=[
                Listing.Status.DRAFT,
                Listing.Status.REJECTED,
            ],
        )



class ListingAttributeValueCreateView(generics.CreateAPIView):
    serializer_class = ListingAttributeValueCreateSerializer
    permission_classes = [permissions.IsAuthenticated]



class MyListingsView(generics.ListAPIView):
    serializer_class = ListingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = Listing.objects.filter(
            seller=self.request.user
        ).select_related(
            'category',
            'province',
            'city',
            'neighborhood',
        ).prefetch_related(
            'images',
            'attribute_values__attribute',
        )

        status = self.request.query_params.get('status')

        valid_statuses = [
            Listing.Status.DRAFT,
            Listing.Status.PENDING,
            Listing.Status.PUBLISHED,
            Listing.Status.REJECTED,
            Listing.Status.ARCHIVED,
            Listing.Status.EXPIRED,
        ]

        if status:
            if status not in valid_statuses:
                raise ValidationError({
                    'status': 'وضعیت انتخاب‌شده معتبر نیست.'
                })

            queryset = queryset.filter(status=status)

        return queryset.order_by('-created_at')

