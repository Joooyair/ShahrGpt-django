from django.urls import path
from Accounts.api import views
from rest_framework_simplejwt.views import TokenRefreshView

app_name = 'Accounts'

urlpatterns = [
    path(
        'create/request-otp/',
        views.CreateUserRequestOTPView.as_view(),
        name='create-request-otp',
    ),
    path(
        'create/verify-otp/',
        views.CreateUserVerifyOTPView.as_view(),
        name='create-verify-otp',
    ),
    path('me/', views.ManageUserView.as_view() , name='me'),
    path('request-otp/', views.RequestOTPView.as_view() , name='request-otp'),
    path('verify-otp/', views.VerifyOTPView.as_view() , name='verify-otp'),
    path('login/', views.UserLoginView.as_view(), name='login'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
]