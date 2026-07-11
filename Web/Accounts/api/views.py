import json

from asgiref.sync import sync_to_async
from django.http import JsonResponse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from adrf.views import APIView
from drf_spectacular.utils import OpenApiExample, extend_schema, inline_serializer
from rest_framework import generics, serializers as drf_serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenViewBase

from Accounts.api.serializers import (
    CustomTokenObtainPairSerializer,
    RequestOTPSerializer,
    TokenPairSerializer,
    UserSerializer,
    VerifyOTPSerializer,
    validation_error_status,
)
from Accounts.services import external_services, internal_services
from Accounts.services.exceptions import (
    InvalidOTPError,
    RateLimitExceeded,
    SignupCacheNotFound,
    TooManyAttemptsError,
)


@extend_schema(
    examples=[
        OpenApiExample(
            "Valid inputs",
            value={
                "phonenumber": "09123456789",
                "password": "string",
                "email": "user@example.com",
                "name": "string",
                "surname": "string",
                "job": 0
                }
        )
    ],
)
class CreateUserView(generics.CreateAPIView):
    serializer_class = UserSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=validation_error_status(serializer.errors),
            )
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED,
            headers=headers,
        )


@extend_schema(
    request=UserSerializer,
    responses={
        200: inline_serializer(
            name="CreateUserOTPSentResponse",
            fields={"message": drf_serializers.CharField()},
        ),
    },
    examples=[
        OpenApiExample(
            "Start signup",
            value={
                "phonenumber": "09123456789",
                "password": "string",
                "email": "user@example.com",
                "first_name": "string",
                "last_name": "string",
            },
            request_only=True,
        )
    ],
)
class CreateUserRequestOTPView(APIView):
    """
    Cache phonenumber + password, generate OTP, send SMS.
    User is created only after CreateUserVerifyOTPView succeeds.
    """
    serializer_class = UserSerializer

    async def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data)
        is_valid = await sync_to_async(serializer.is_valid)()
        if not is_valid:
            return Response(
                serializer.errors,
                status=validation_error_status(serializer.errors),
            )

        phonenumber = serializer.validated_data["phonenumber"]
        await sync_to_async(internal_services.cache_signup)(serializer.validated_data)

        try:
            otp = await sync_to_async(internal_services.generate_and_save_otp)(
                phonenumber,
            )
        except RateLimitExceeded as exc:
            return Response({"detail": str(exc.detail)}, status=exc.status_code)

        await external_services.send_sms(phonenumber, otp)
        return Response({"message": "OTP sent"}, status=status.HTTP_200_OK)


@extend_schema(
    request=VerifyOTPSerializer,
    responses={201: TokenPairSerializer},
    examples=[
        OpenApiExample(
            "Verify signup OTP",
            value={"phonenumber": "09123456789", "otp": "123456"},
            request_only=True,
        )
    ],
)
class CreateUserVerifyOTPView(generics.GenericAPIView):
    """Verify OTP, then create the user from the cached phone + password."""
    serializer_class = VerifyOTPSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        phonenumber = serializer.validated_data["phonenumber"]
        otp = serializer.validated_data["otp"]

        try:
            user = internal_services.create_user_from_signup_cache(phonenumber, otp)
        except (InvalidOTPError, TooManyAttemptsError, SignupCacheNotFound) as exc:
            return Response({"detail": str(exc.detail)}, status=exc.status_code)

        return Response(
            internal_services.get_tokens_for_user(user),
            status=status.HTTP_201_CREATED,
        )


class ManageUserView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user


class UserLoginView(TokenViewBase):
    serializer_class = CustomTokenObtainPairSerializer


@extend_schema(
    examples=[
        OpenApiExample(
            "Valid phone number",
            value={"phonenumber": "09123456789"}
        )
    ],
)
@method_decorator(csrf_exempt, name="dispatch")
class RequestOTPView(View):
    serializer_class = RequestOTPSerializer

    async def post(self, request):
        try:
            payload = json.loads(request.body.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return JsonResponse(
                {"detail": "Invalid JSON payload."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = self.serializer_class(data=payload)
        is_valid = await sync_to_async(serializer.is_valid)()
        if not is_valid:
            return JsonResponse(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        phonenumber = serializer.validated_data["phonenumber"]
        try:
            otp = await sync_to_async(internal_services.generate_and_save_otp)(
                phonenumber,
            )
        except RateLimitExceeded as exc:
            return JsonResponse(
                {"detail": str(exc.detail)},
                status=exc.status_code,
            )
        await external_services.send_sms(phonenumber, otp)

        return JsonResponse(
            {"message": "OTP sent"},
            status=status.HTTP_200_OK,
        )


@method_decorator(csrf_exempt, name="dispatch")
class VerifyOTPView(View):
    serializer_class = VerifyOTPSerializer

    def post(self, request):
        try:
            payload = json.loads(request.body.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return JsonResponse(
                {"detail": "Invalid JSON payload."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = self.serializer_class(data=payload)
        if not serializer.is_valid():
            return JsonResponse(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        phonenumber = serializer.validated_data["phonenumber"]
        otp = serializer.validated_data["otp"]

        try:
            internal_services.verify_otp(phonenumber, otp)
        except (InvalidOTPError, TooManyAttemptsError) as exc:
            return JsonResponse(
                {"detail": str(exc.detail)},
                status=exc.status_code,
            )

        user = internal_services.get_or_create_user_by_phone(phonenumber)
        tokens = internal_services.get_tokens_for_user(user)
        return JsonResponse(tokens, status=status.HTTP_200_OK)
