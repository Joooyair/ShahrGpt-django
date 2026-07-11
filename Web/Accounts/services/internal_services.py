import secrets

import redis
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.tokens import RefreshToken

from Accounts.services.exceptions import (
    InvalidOTPError,
    RateLimitExceeded,
    TooManyAttemptsError,
)

redis_client = redis.Redis(
    host='redis',
    port=6379,
    db=0,
    decode_responses=True
)

def _check_rate_limit(phonenumber, limit=1, window=120):
    """
    Checks if the user has exceeded the OTP request limit.
    limit: Max number of requests allowed.
    window: Time window in seconds.
    """
    key = f"rate_limit:otp:{phonenumber}"
    
    # Get current count
    count = redis_client.get(key)
    
    if count and int(count) >= limit:
        return False  # Rate limit exceeded
    
    
    pipeline = redis_client.pipeline()
    pipeline.incr(key)
    if not count:  # Set expiration only on the first request in the window
        pipeline.expire(key, window)
    pipeline.execute()
    
    return True

def _check_verify_attempts(phonenumber, limit=5, window=120):
    """
    Checks if the user has exceeded the OTP verification attempt limit.
    """
    key = f"otp_attempts:{phonenumber}"
    count = redis_client.get(key)

    if count and int(count) >= limit:
        return False

    return True

def _increment_verify_attempts(phonenumber, window=120):
    key = f"otp_attempts:{phonenumber}"
    count = redis_client.get(key)

    pipeline = redis_client.pipeline()
    pipeline.incr(key)
    if not count:
        pipeline.expire(key, window)
    pipeline.execute()

def _clear_verify_attempts(phonenumber):
    redis_client.delete(f"otp_attempts:{phonenumber}")

def _save_otp(phonenumber, otp):
    redis_client.setex(
        f"otp:{phonenumber}",
        120,
        otp
    )

def _generate_otp():
    return f"{secrets.randbelow(10**6):06d}"

def generate_and_save_otp(phonenumber):
    if not _check_rate_limit(phonenumber):
        raise RateLimitExceeded()

    otp = _generate_otp()
    _save_otp(phonenumber, otp)
    return otp

def verify_otp(phonenumber, otp):
    if not _check_verify_attempts(phonenumber):
        raise TooManyAttemptsError()

    saved = redis_client.get(f"otp:{phonenumber}")

    if saved is None or saved != otp:
        _increment_verify_attempts(phonenumber)
        raise InvalidOTPError()

    redis_client.delete(f"otp:{phonenumber}")
    _clear_verify_attempts(phonenumber)
    return True

def _normalize_phonenumber(phonenumber):
    phonenumber = phonenumber.strip()
    if phonenumber.startswith("+98"):
        phonenumber = "0" + phonenumber[3:]
    return phonenumber


def get_or_create_user_by_phone(phonenumber):
    User = get_user_model()
    normalized = _normalize_phonenumber(phonenumber)

    try:
        return User.objects.get(phonenumber=normalized)
    except User.DoesNotExist:
        return User.objects.create_user(phonenumber=normalized)

def get_tokens_for_user(user):
    refresh = RefreshToken.for_user(user)

    return {
        "refresh": str(refresh),
        "access": str(refresh.access_token),
    }
