import asyncio

from asgiref.sync import sync_to_async
from django.contrib.auth import get_user_model
from drf_spectacular.utils import OpenApiExample, extend_schema
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from Accounts.api.serializers import (
    RequestOTPSerializer,
    TokenPairSerializer,
    UserSerializer,
    VerifyOTPSerializer,
)
from Accounts.services import external_services, internal_services


@extend_schema(
    examples=[
        OpenApiExample(
            "Valid inputs",
            value={
                "phonenumber": "+989123456789",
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
 
class ManageUserView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = UserSerializer
    
    def get_object(self):
        return self.request.user
    
@extend_schema(
    examples=[
        OpenApiExample(
            "Valid phone number",
            value={"phonenumber": "+989123456789"}
        )
    ],
)    
class RequestOTPView(generics.GenericAPIView):
    serializer_class = RequestOTPSerializer

    async def post(self, request):
        serializer = self.get_serializer(data=request.data)
        await sync_to_async(serializer.is_valid)(raise_exception=True)

        phonenumber = serializer.validated_data["phonenumber"]
        otp = await asyncio.to_thread(
            internal_services.generate_and_save_otp,
            phonenumber,
        )
        await external_services.send_sms(phonenumber, otp)

        return Response({"message": "OTP sent"}, status=status.HTTP_200_OK)

# @extend_schema(
#     examples=[
#         OpenApiExample(
#             "Valid phone number",
#             value={
#                 "phonenumber": "+989123456789",
#                 "otp":"123456"}
#         )
#     ],
# )  
class VerifyOTPView(generics.GenericAPIView):
    serializer_class = VerifyOTPSerializer


    @extend_schema(
        request=VerifyOTPSerializer,
        responses={200: TokenPairSerializer},
        examples=[
            OpenApiExample(
                "Valid phone number",
                value={
                    "phonenumber": "+989123456789",
                    "otp": "123456"
                },
                request_only=True,  # IMPORTANT
            )
        ],
    )
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        phonenumber = serializer.validated_data["phonenumber"]
        otp = serializer.validated_data["otp"]

        if not internal_services.verify_otp(phonenumber, otp):
            return Response({"error": "Invalid OTP"}, status=status.HTTP_400_BAD_REQUEST)

        user, _ = get_user_model().objects.get_or_create(phonenumber=phonenumber)
        tokens = internal_services.get_tokens_for_user(user)
        return Response(tokens, status=status.HTTP_200_OK)