from django.urls import path
import Job.api.views


app_name = 'Job'

urlpatterns = [
    # path('create/', Job.api.views.CreateJobView.as_view(), name='create'),
    path('<int:pk>/', Job.api.views.ManageJobView.as_view(), name='job'),
    path('', Job.api.views.JobListView.as_view(), name='list'),    
]