from django.urls import path
from . import views, auth_views

urlpatterns = [
    path('', views.home, name='home'),

    path('auth/request-otp/', auth_views.web_request_otp, name='request_otp'),
    path('auth/verify-otp/', auth_views.web_verify_otp, name='verify_otp'),
    path('logout/', auth_views.web_logout, name='site_logout'),

    path('category/<str:slug>/', views.category_detail, name='category_detail'),

    path('select-city/', views.select_city, name='select_city'),

    path('listing/create/', views.create_listing, name='create_listing'),
    path(
        'listing/attributes/',
        views.listing_attributes,
        name='listing_attributes'
    ),
]
