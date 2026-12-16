
from rest_framework import generics
from rest_framework.permissions import AllowAny

from .models import Category
from .serializers import (
    CategoryListSerializer,
    CategoryDetailSerializer,
)


class CategoryListView(generics.ListAPIView):
    serializer_class = CategoryListSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        return Category.objects.filter(
            is_active=True,
            parent__isnull=True
        ).order_by('sort_order', 'name')


class CategoryDetailView(generics.RetrieveAPIView):
    serializer_class = CategoryDetailSerializer
    permission_classes = [AllowAny]
    lookup_field = 'slug'

    def get_queryset(self):
        return Category.objects.filter(
            is_active=True
        ).prefetch_related(
            'attributes__options',
            'children'
        )
