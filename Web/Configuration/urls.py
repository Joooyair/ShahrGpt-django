from django.contrib import admin
from django.urls import path, include
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView


urlpatterns = [
    path('admin/', admin.site.urls),
    path('schema/', SpectacularAPIView.as_view(), name='api_schema'),
    path('docs/',SpectacularSwaggerView.as_view(url_name='api_schema'), name='api_docs'),
    path('auth/', include('accounts.urls')),
    path('jobs/', include('job.urls'))
]
