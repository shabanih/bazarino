
from django.urls import path

from .views import (
    ListingListCreateView,
    ListingDetailView, ListingImageCreateView, ListingAttributeValueCreateView, MyListingsView, SubmitListingView,
    ListingImageDeleteView, ListingImageOrderUpdateView,
)

urlpatterns = [
    path('', ListingListCreateView.as_view(), name='listing-list-create'),
    path('<int:pk>/', ListingDetailView.as_view(), name='listing-detail'),
    path(
        'images/',
        ListingImageCreateView.as_view(),
        name='listing-image-create'
    ),
    path(
        'attributes/',
        ListingAttributeValueCreateView.as_view(),
        name='listing-attribute-create'
    ),
    path(
        'my/',
        MyListingsView.as_view(),
        name='my-listings'
    ),
    path(
        '<int:pk>/submit/',
        SubmitListingView.as_view(),
        name='listing-submit',
    ),
    path(
        'images/<int:pk>/',
        ListingImageDeleteView.as_view(),
        name='listing-image-delete',
    ),
    path(
        'images/<int:pk>/order/',
        ListingImageOrderUpdateView.as_view(),
        name='listing-image-order-update',
    ),
]
