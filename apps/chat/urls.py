from django.urls import path

from .views import (
    ConversationListCreateView,
    MessageListCreateView, ArchiveConversationView, UnarchiveConversationView,
)

urlpatterns = [
    path(
        'conversations/',
        ConversationListCreateView.as_view(),
        name='conversation-list-create',
    ),
    path(
        'conversations/<int:conversation_id>/messages/',
        MessageListCreateView.as_view(),
        name='conversation-messages',
    ),
    path(
        'conversations/<int:conversation_id>/archive/',
        ArchiveConversationView.as_view(),
        name='conversation-archive'
    ),
    path(
        'conversations/<int:conversation_id>/unarchive/',
        UnarchiveConversationView.as_view(),
        name='conversation-unarchive'
    ),
]