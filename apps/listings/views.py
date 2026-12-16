from django.db.models import F
from rest_framework import generics, permissions, parsers
from rest_framework.exceptions import PermissionDenied

from .models import Listing
from .serializers import ListingSerializer, ListingImageCreateSerializer, ListingAttributeValueCreateSerializer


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

            if category_id:
                queryset = queryset.filter(category_id=category_id)

            if city_id:
                queryset = queryset.filter(city_id=city_id)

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
