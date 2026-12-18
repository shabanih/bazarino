from decimal import Decimal, InvalidOperation
from django.db.models.expressions import RawSQL
from django.db import models
from django.db.models import F, DecimalField, Func, Value
from django.db.models.functions import Cast
from rest_framework import generics, permissions, parsers
from rest_framework.exceptions import PermissionDenied, ValidationError

from .models import Listing, ListingAttributeValue
from .serializers import (
    ListingSerializer,
    ListingImageCreateSerializer,
    ListingAttributeValueCreateSerializer,
)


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

            min_price = self.request.query_params.get('min_price')
            max_price = self.request.query_params.get('max_price')

            if min_price:
                queryset = queryset.filter(price__gte=min_price)

            if max_price:
                queryset = queryset.filter(price__lte=max_price)

            is_negotiable = self.request.query_params.get('is_negotiable')

            if is_negotiable in ['true', 'false']:
                queryset = queryset.filter(
                    is_negotiable=(is_negotiable == 'true')
                )

            # فیلتر ویژگی‌های اختصاصی دسته‌بندی
            for key, value in self.request.query_params.items():
                if not key.startswith('attribute_') or not value or ',' in value:
                    continue

                attribute_id = key.replace('attribute_', '')

                if not attribute_id.isdigit():
                    continue

                # ویژگی‌های چندانتخابی در بخش جداگانه فیلتر می‌شوند.
                from apps.categories.models import CategoryAttribute

                is_multiselect = CategoryAttribute.objects.filter(
                    id=int(attribute_id),
                    field_type='multiselect',
                ).exists()

                if is_multiselect:
                    continue

                queryset = queryset.filter(
                    attribute_values__attribute_id=int(attribute_id),
                    attribute_values__attribute__is_active=True,
                    attribute_values__value=value,
                ).distinct()

            # فیلتر بازه‌ای ویژگی‌های عددی
            numeric_filters = {}

            for key, value in self.request.query_params.items():
                if key.endswith('_min') or key.endswith('_max'):
                    attribute_key = key.rsplit('_', 1)[0]

                    if not attribute_key.startswith('attribute_'):
                        continue

                    attribute_id = attribute_key.replace('attribute_', '')

                    if not attribute_id.isdigit():
                        continue

                    try:
                        numeric_value = Decimal(value)
                    except (InvalidOperation, TypeError):
                        raise ValidationError({
                            key: 'مقدار فیلتر باید عددی باشد.'
                        })

                    if not numeric_value.is_finite():
                        raise ValidationError({
                            key: 'مقدار فیلتر معتبر نیست.'
                        })

                    numeric_filters.setdefault(int(attribute_id), {})[
                        key.rsplit('_', 1)[1]
                    ] = numeric_value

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
                        DecimalField(max_digits=20, decimal_places=4)
                    )
                )
                # اعتبارسنجی حداقل و حداکثر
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

                placeholders = ', '.join(['%s'] * len(selected_values))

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
                        int(attribute_id),
                        'multiselect',
                        *selected_values,
                    ],
                ).distinct()

            condition = self.request.query_params.get('condition')

            if condition in [
                Listing.Condition.NEW,
                Listing.Condition.USED,
                Listing.Condition.REFURBISHED,
            ]:
                queryset = queryset.filter(condition=condition)

            transaction_type = self.request.query_params.get('transaction_type')

            if transaction_type in [
                Listing.TransactionType.SALE,
                Listing.TransactionType.FREE,
            ]:
                queryset = queryset.filter(transaction_type=transaction_type)

            search = self.request.query_params.get('search')

            if search:
                queryset = queryset.filter(
                    models.Q(title__icontains=search) |
                    models.Q(description__icontains=search)
                )

            ordering = self.request.query_params.get('ordering')

            if ordering == 'price':
                queryset = queryset.order_by('price', '-created_at')

            elif ordering == '-price':
                queryset = queryset.order_by('-price', '-created_at')

            elif ordering == 'oldest':
                queryset = queryset.order_by('created_at')

            else:
                queryset = queryset.order_by('-created_at')

            return queryset

        return queryset.filter(seller=self.request.user)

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
            'images',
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
        if serializer.instance.seller_id != self.request.user.id:
            raise PermissionDenied(
                'شما اجازه ویرایش این آگهی را ندارید.'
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



class ListingImageCreateView(generics.CreateAPIView):
    serializer_class = ListingImageCreateSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [
        parsers.MultiPartParser,
        parsers.FormParser,
    ]

    def get_queryset(self):
        return Listing.objects.all()


class ListingAttributeValueCreateView(generics.CreateAPIView):
    serializer_class = ListingAttributeValueCreateSerializer
    permission_classes = [permissions.IsAuthenticated]


class MyListingsView(generics.ListAPIView):
    serializer_class = ListingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Listing.objects.filter(
            seller=self.request.user
        ).select_related(
            'category',
            'province',
            'city',
            'neighborhood',
        ).prefetch_related(
            'images',
            'attribute_values__attribute',
        ).order_by('-created_at')
