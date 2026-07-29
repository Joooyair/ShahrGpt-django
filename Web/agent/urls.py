from django.urls import path

from agent.api import conversation_views, views

app_name = "Agent"

urlpatterns = [
    path("response/", views.GetAgentResponseView.as_view(), name="get-agent-response"),
    path("widget/", views.GetAgentWidgetResponseView.as_view(), name="get-agent-widget-response"),
    path(
        "conversations/",
        conversation_views.ConversationListCreateView.as_view(),
        name="conversation-list-create",
    ),
    path(
        "conversations/<uuid:pk>/",
        conversation_views.ConversationDetailView.as_view(),
        name="conversation-detail",
    ),
    path(
        "conversations/<uuid:conversation_id>/messages/",
        conversation_views.ConversationMessageListView.as_view(),
        name="conversation-messages",
    ),
]
