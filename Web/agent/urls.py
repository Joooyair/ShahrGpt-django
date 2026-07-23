from django.urls import path, include
from agent.api import views

app_name = 'Agent'

urlpatterns = [
    path('response/', views.GetAgentResponseView.as_view(), name= 'get-agent-response'),
    path('widget/', views.GetAgentWidgetResponseView.as_view(), name= 'get-agent-widget-response'),
]
