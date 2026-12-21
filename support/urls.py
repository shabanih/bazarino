
from django.urls import path
from . import views

app_name = 'support'

urlpatterns = [
    path('', views.SupportTicketListCreateView.as_view(), name='ticket-list-create'),

    path('<int:pk>/', views.SupportTicketDetailView.as_view(), name='ticket-detail'),

    path(
        '<int:ticket_id>/messages/',
        views.SupportMessageListCreateView.as_view(),
        name='message-list-create'
    ),
    path(
        'admin/<int:ticket_id>/reply/',
        views.SupportAdminReplyView.as_view(),
        name='admin-reply'
    ),
]
