from django.urls import path
from . import views, auth_views

urlpatterns = [
    path('', views.home, name='home'),

    path('auth/request-otp/', auth_views.web_request_otp, name='request_otp'),
    path('auth/verify-otp/', auth_views.web_verify_otp, name='verify_otp'),
    path('logout/', auth_views.web_logout, name='site_logout'),

    path('terms/', views.terms, name='terms'),
    path('about/', views.about, name='about'),

    path('category/<str:slug>/', views.category_detail, name='category_detail'),

    path('select-city/', views.select_city, name='select_city'),
    path(
        'api/reverse-geocode/',
        views.reverse_geocode,
        name='reverse_geocode'
    ),

    path('listing/create/', views.create_listing, name='create_listing'),
    path('my-listings/', views.my_listings, name='my_listings'),

    path('my-favorit/', views.favorite_list, name='favorite_list'),
    path(
        'remove/<int:listing_id>/',
        views.remove_favorite,
        name='remove_favorite'
    ),

    path(
        'listing/attributes/',
        views.listing_attributes,
        name='listing_attributes'
    ),
    path(
        'listings/<int:pk>/edit/',
        views.edit_listing,
        name='edit_listing'
    ),
    path(
        'listing/<int:listing_id>/create/',
        views.create_listing_report,
        name='create_listing_report'
    ),
    path(
        'web/note/save/<int:listing_id>/',
        views.save_listing_note,
        name='save_listing_note'
    ),

    # حذف یادداشت
    path(
        'web/note/delete/<int:listing_id>/',
        views.delete_listing_note,
        name='delete_listing_note'
    ),
    path('chat/', views.chat_list, name='chat_list'),

    path(
        'chat/start/<int:listing_id>/',
        views.start_conversation,
        name='start_conversation'
    ),

    path(
        'chat/<int:conversation_id>/',
        views.chat_detail,
        name='chat_detail'
    ),

    path(
        'chat/<int:conversation_id>/send/',
        views.send_message,
        name='send_message'
    ),

    path(
        'chat/cleanup/<int:conversation_id>/',
        views.cleanup_empty_conversation,
        name='cleanup_empty_conversation'
    ),

    path(
        'chat/<int:conversation_id>/archive/',
        views.archive_conversation,
        name='archive_conversation'
    ),
    path('chat/', views.chat_list, name='chat_list'),

    path(
        'chat/start/<int:listing_id>/',
        views.start_conversation,
        name='start_conversation'
    ),

    path(
        'chat/<int:conversation_id>/',
        views.chat_detail,
        name='chat_detail'
    ),

    path(
        'chat/<int:conversation_id>/send/',
        views.send_message,
        name='send_message'
    ),

    path(
        'chat/<int:conversation_id>/archive/',
        views.archive_conversation,
        name='archive_conversation'
    ),
    path(
        'recent-views/',
        views.recent_listing_views,
        name='recent_listing_views'
    ),
    path(
        'listings/<int:pk>/archive/',
        views.archive_listing,
        name='archive_listing'
    ),
    path(
        'listings/<int:pk>/restore/',
        views.restore_listing,
        name='restore_listing'
    ),
    path(
        'listing/<int:listing_id>/promotion/',
        views.listing_promotion_page,
        name='listing_promotion_page'
    ),

    path(
        'listing/<int:listing_id>/promotion/submit/',
        views.create_listing_promotion,
        name='create_listing_promotion'
    ),

]
