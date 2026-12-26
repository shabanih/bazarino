from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include
from rest_framework_simplejwt.views import TokenRefreshView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('web.urls')),
    path('admin-panel/', include('admin_panel.urls')),

    # Accounts API
    path('api/accounts/', include('apps.accounts.urls')),

    path(
        'api/token/refresh/',
        TokenRefreshView.as_view(),
        name='token-refresh'
    ),

    # Locations API
    path('api/locations/', include('apps.locations.urls')),

    # Categories API
    path('api/categories/', include('apps.categories.urls')),

    # Listings API
    path('api/listings/', include('apps.listings.urls')),

    # Favorites API
    path('api/favorites/', include('apps.favorites.urls')),

    # Chat API
    path('api/chat/', include('apps.chat.urls')),

    path('api/reports/', include('apps.reports.urls')),

    path('api/notifications/', include('apps.notifications.urls')),

    # Support API
    path('api/support/', include('support.urls')),

    path('support/', include('support.site_urls')),
]
# if settings.DEBUG:
#     urlpatterns += static(
#         settings.MEDIA_URL,
#         document_root=settings.MEDIA_ROOT
#     )

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
