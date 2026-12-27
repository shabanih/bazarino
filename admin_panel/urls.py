from django.urls import path
from . import views

urlpatterns = [
    path('', views.admin_dashboard, name='dashboard'),
    path('login-admin/', views.admin_login_view, name='login_admin'),
    path('logout-admin/', views.logout_admin, name='logout_admin'),

    # مدیریت کاربران
    path('users/', views.admin_users, name='users'),
    path('users/<int:user_id>/', views.admin_user_detail, name='user_detail'),
    path(
        'users/<int:user_id>/toggle-status/',
        views.toggle_user_status,
        name='toggle_user_status'
    ),
    # مدیریت آگهی‌ها
    path(
        'listings/<int:listing_id>/',
        views.admin_listing_detail,
        name='admin_listing_detail'
    ),
    path(
        'listings/<int:listing_id>/publish/',
        views.publish_listing,
        name='publish_listing'
    ),
    path(
        'listings/<int:listing_id>/reject/',
        views.reject_listing,
        name='reject_listing'
    ),
    path(
        'listings/<int:listing_id>/unpublish/',
        views.unpublish_listing,
        name='unpublish_listing'
    ),
    path(
        'listings/',
        views.admin_listings,
        name='listings'
    ),
    path(
        'listings/<int:listing_id>/archive/',
        views.archive_listing,
        name='archive_listing'
    ),
    path(
        'listings/<int:listing_id>/restore/',
        views.restore_archived_listing,
        name='restore_archived_listing'
    ),

]
