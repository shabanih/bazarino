from django.urls import path
from . import site_views

urlpatterns = [
    path('', site_views.support_home, name='user_ticket'),
    path('create/', site_views.support_ticket_create, name='create'),
    path('<int:pk>/', site_views.support_ticket_detail, name='detail'),
    path(
        'close/<int:pk>/',
        site_views.support_ticket_close,
        name='ticket-close'
    ),
]
