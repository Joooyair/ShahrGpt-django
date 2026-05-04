from django.urls import path
from user.api import views
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

app_name = 'user'

urlpatterns = [
    path('create/', views.CreateUserView.as_view(), name='create'),
    path('me/', views.ManageUserView.as_view() , name='me'),
    path('auth/request-otp/', views.RequestOTPView.as_view() , name='request-otp'),
    path('auth/verify-otp/', views.VerifyOTPView.as_view() , name='verify-otp'),
    path('auth/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
]