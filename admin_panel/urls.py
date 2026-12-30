from django.urls import path
from . import views, cat_views, attribute_views, location_views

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
    # مدیریت دسته‌بندی‌ها
    path(
        'categories/',
        cat_views.admin_categories,
        name='admin_categories'
    ),
    path(
        'categories/add/',
        cat_views.add_category,
        name='add_category'
    ),
    path(
        'categories/<int:category_id>/edit/',
        cat_views.edit_category,
        name='edit_category'
    ),
    path(
        'categories/<int:category_id>/toggle-status/',
        cat_views.toggle_category_status,
        name='toggle_category_status'
    ),
    path(
        'categories/<int:category_id>/delete/',
        cat_views.delete_category,
        name='delete_category'
    ),
    path(
        'categories/<int:category_id>/attributes/',
        attribute_views.admin_category_attributes,
        name='admin_category_attributes'
    ),
    path(
        'categories/<int:category_id>/attributes/add/',
        attribute_views.add_category_attribute,
        name='add_category_attribute'
    ),
    path(
        'categories/<int:category_id>/attributes/<int:attribute_id>/edit/',
        attribute_views.edit_category_attribute,
        name='edit_category_attribute'
    ),
    path(
        'categories/<int:category_id>/attributes/<int:attribute_id>/options/add/',
        attribute_views.add_category_attribute_option,
        name='add_category_attribute_option'
    ),
    path(
        'categories/<int:category_id>/attributes/<int:attribute_id>/options/<int:option_id>/delete/',
        attribute_views.delete_category_attribute_option,
        name='delete_category_attribute_option'
    ),
    path(
        'categories/<int:category_id>/attributes/<int:attribute_id>/delete/',
        attribute_views.delete_category_attribute,
        name='delete_category_attribute'
    ),

    # مدیریت موقعیت‌ها - استان‌ها
    path(
        'locations/provinces/',
        location_views.admin_provinces,
        name='admin_provinces'
    ),
    path(
        'locations/provinces/add/',
        location_views.add_province,
        name='add_province'
    ),
    path(
        'locations/provinces/<int:province_id>/toggle-status/',
        location_views.toggle_province_status,
        name='toggle_province_status'
    ),

    # مدیریت شهرهای هر استان
    path(
        'locations/provinces/<int:province_id>/cities/',
        location_views.admin_cities,
        name='admin_cities'
    ),
    path(
        'locations/provinces/<int:province_id>/cities/add/',
        location_views.add_city,
        name='add_city'
    ),
    path(
        'locations/cities/<int:city_id>/toggle-status/',
        location_views.toggle_city_status,
        name='toggle_city_status'
    ),
    # مدیریت محله‌ها
    path(
        'locations/cities/<int:city_id>/neighborhoods/',
        location_views.admin_neighborhoods,
        name='admin_neighborhoods'
    ),
    path(
        'locations/cities/<int:city_id>/neighborhoods/add/',
        location_views.add_neighborhood,
        name='add_neighborhood'
    ),
    path(
        'locations/neighborhoods/<int:neighborhood_id>/toggle-status/',
        location_views.toggle_neighborhood_status,
        name='toggle_neighborhood_status'
    ),
    path(
        'locations/neighborhoods/<int:neighborhood_id>/edit/',
        location_views.edit_neighborhood,
        name='edit_neighborhood'
    ),
    path(
        'locations/neighborhoods/<int:neighborhood_id>/delete/',
        location_views.delete_neighborhood,
        name='delete_neighborhood'
    ),
    # ویرایش استان
    path(
        'locations/provinces/<int:province_id>/edit/',
        location_views.edit_province,
        name='edit_province'
    ),

    # ویرایش شهر
    path(
        'locations/cities/<int:city_id>/edit/',
        location_views.edit_city,
        name='edit_city'
    ),

]
