from django.urls import path
import job.views


app_name = 'job'

urlpatterns = [
    path('create/', job.views.CreateJobView.as_view(), name='create'),
]