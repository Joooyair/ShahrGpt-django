import json
import secrets

import redis
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from rest_framework_simplejwt.tokens import RefreshToken

from Accounts.services.exceptions import (
    InvalidOTPError,
    RateLimitExceeded,
    SignupCacheNotFound,
    TooManyAttemptsError,
)

User = get_user_model()

redis_client = redis.Redis(
    host='redis',
    port=6379,
    db=0,
    decode_responses=True
)

def _normalize_phonenumber(phonenumber):
    phonenumber = phonenumber.strip()
    if phonenumber.startswith("+98"):
        phonenumber = "0" + phonenumber[3:]
    return phonenumber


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
    phonenumber = _normalize_phonenumber(phonenumber)
    if not _check_rate_limit(phonenumber):
        raise RateLimitExceeded()

    otp = _generate_otp()
    _save_otp(phonenumber, otp)
    return otp

def verify_otp(phonenumber, otp):
    phonenumber = _normalize_phonenumber(phonenumber)
    if not _check_verify_attempts(phonenumber):
        raise TooManyAttemptsError()

    saved = redis_client.get(f"otp:{phonenumber}")

    if saved is None or saved != otp:
        _increment_verify_attempts(phonenumber)
        raise InvalidOTPError()

    redis_client.delete(f"otp:{phonenumber}")
    _clear_verify_attempts(phonenumber)
    return True


def cache_signup(validated_data: dict) -> str:
    """Cache phone + password (and optional profile fields) until OTP is verified."""
    phonenumber = _normalize_phonenumber(validated_data["phonenumber"])
    job = validated_data.get("job", None)
    redis_client.setex(
        f"signup:{phonenumber}",
        120,
        json.dumps({
            "password": make_password(validated_data["password"]),
            "email": validated_data.get("email", None),
            "first_name": validated_data.get("first_name",None),
            "last_name": validated_data.get("last_name", None),
            "job_id": job.pk if job is not None else None,
        }),
    )
    return phonenumber


def create_user_from_signup_cache(phonenumber, otp: str):
    """Verify OTP, then create the user from the cached signup data."""
    phonenumber = _normalize_phonenumber(phonenumber)
    verify_otp(phonenumber, otp)

    raw = redis_client.get(f"signup:{phonenumber}")
    if not raw:
        raise SignupCacheNotFound()

    data = json.loads(raw)
    redis_client.delete(f"signup:{phonenumber}")

    user = User(
        phonenumber=phonenumber,
        email=data.get("email", None),
        first_name=data.get("first_name", None),
        last_name=data.get("last_name", None ),
        job_id=data.get("job_id", None),
    )
    user.password = data["password"]
    user.save()
    return user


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
