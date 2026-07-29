"""Optional JWT authentication for async Django views."""

from asgiref.sync import sync_to_async
from django.contrib.auth.models import AbstractBaseUser
from rest_framework.request import Request
from rest_framework_simplejwt.authentication import JWTAuthentication


async def get_authenticated_user(request) -> AbstractBaseUser | None:
    """Return the user when a valid Bearer token is present; otherwise None."""
    drf_request = Request(request)
    auth = JWTAuthentication()
    try:
        result = await sync_to_async(auth.authenticate)(drf_request)
    except Exception:
        return None
    if result is None:
        return None
    user, _token = result
    if user is None or not user.is_active:
        return None
    return user
