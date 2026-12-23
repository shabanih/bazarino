
from django.urls import path

from .views import (
    CategoryListView,
    CategoryDetailView, CategoryCreateView, CategoryAttributeCreateView,
)

urlpatterns = [
    path('', CategoryListView.as_view(), name='category-list'),
    path('manage/create/', CategoryCreateView.as_view(), name='category-create'),
    path('manage/attributes/create/', CategoryAttributeCreateView.as_view(), name='category-attribute-create'),
    path('<str:slug>/', CategoryDetailView.as_view(), name='category-detail'),
]