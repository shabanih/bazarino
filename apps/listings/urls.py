
from django.urls import path

from web import views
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
    path(
        'listing/<int:pk>/',
        views.listing_detail,
        name='listing_detail'
    ),
    path(
        'web/toggle/<int:listing_id>/',
        views.toggle_favorite,
        name='toggle_favorite'
    ),
    path(
        'note/save/<int:listing_id>/',
        views.save_listing_note,
        name='save_listing_note'
    ),
    path(
        'note/delete/<int:listing_id>/',
        views.delete_listing_note,
        name='delete_listing_note'
    ),

]
