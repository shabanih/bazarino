
from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAdminUser

from .models import Category, CategoryAttribute
from .serializers import (
    CategoryListSerializer,
    CategoryDetailSerializer, CategoryWriteSerializer, CategoryAttributeWriteSerializer,
)


class CategoryListView(generics.ListAPIView):
    serializer_class = CategoryListSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        queryset = Category.objects.filter(
            is_active=True
        ).order_by('sort_order', 'name')

        parent_id = self.request.query_params.get('parent')

        if parent_id:
            queryset = queryset.filter(parent_id=parent_id)
        else:
            queryset = queryset.filter(parent__isnull=True)

        return queryset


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



class CategoryCreateView(generics.CreateAPIView):
    queryset = Category.objects.all()
    serializer_class = CategoryWriteSerializer
    permission_classes = [IsAdminUser]


class CategoryAttributeCreateView(generics.CreateAPIView):
    queryset = CategoryAttribute.objects.all()
    serializer_class = CategoryAttributeWriteSerializer
    permission_classes = [IsAdminUser]
