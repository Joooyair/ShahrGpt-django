from django.contrib.auth import authenticate, get_user_model
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from Accounts.services.exceptions import InvalidCredentialsError
from Job.models import Job

class UserSerializer(serializers.ModelSerializer):
    job = serializers.PrimaryKeyRelatedField(
        queryset=Job.objects.all(),
        allow_null=True,
        required=False,
        help_text="Optional. Job ID associated with the user. Can be null."
    )

    job_detail = serializers.SerializerMethodField()

    class Meta:
        model = get_user_model()
        fields = [
            'phonenumber',
            'password',
            'email',
            'first_name',
            'last_name',
            'job',
            'job_detail'
        ]
        extra_kwargs = {
            'password': {'write_only':True, 'min_length': 5},
            'job_detail': {'read_only':True},
        }
    
    def get_job_detail(self, obj):
        if obj.job:
            return {
                "occupation": obj.job.occupation,
                'description': obj.job.description,
                'is_active': obj.job.is_active,
            }
        return None

    def create(self, validated_data):
        return get_user_model().objects.create_user(**validated_data)
    
    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)    
        user = super().update(instance, validated_data)  

        if password:
            user.set_password(password)    
            user.save()

        return user

class RequestOTPSerializer(serializers.Serializer):
    phonenumber = serializers.CharField()

class VerifyOTPSerializer(serializers.Serializer):
    phonenumber = serializers.CharField()
    otp = serializers.CharField()

class TokenPairSerializer(serializers.Serializer):
    refresh = serializers.CharField()
    access = serializers.CharField()


class CustomTokenObtainPairSerializer(serializers.Serializer):
    phonenumber = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        phonenumber = attrs.get("phonenumber")
        password = attrs.get("password")

        user = authenticate(phonenumber=phonenumber, password=password)

        if not user:
            raise InvalidCredentialsError()

        refresh = RefreshToken.for_user(user)

        return {
            "refresh": str(refresh),
            "access": str(refresh.access_token),
        }
