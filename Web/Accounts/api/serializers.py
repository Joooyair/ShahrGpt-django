from django.contrib.auth import authenticate, get_user_model
from rest_framework import serializers, status
from rest_framework.validators import UniqueValidator
from rest_framework_simplejwt.tokens import RefreshToken

from Accounts.services.exceptions import InvalidCredentialsError
from Job.models import Job

User = get_user_model()


def validation_error_status(errors) -> int:
    """Use 409 when the failure is a uniqueness conflict; otherwise 400."""
    for error_detail in errors.values():
        details = error_detail if isinstance(error_detail, list) else [error_detail]
        for detail in details:
            if getattr(detail, "code", None) == "unique":
                return status.HTTP_409_CONFLICT
    return status.HTTP_400_BAD_REQUEST


class UserSerializer(serializers.ModelSerializer):
    phonenumber = serializers.CharField(
        max_length=15,
        validators=[
            UniqueValidator(
                queryset=User.objects.all(),
                message="کاربری با این شماره تلفن قبلاً ثبت شده است.",
            )
        ],
        error_messages={
            "required": "شماره تلفن الزامی است.",
            "blank": "شماره تلفن نمی‌تواند خالی باشد.",
        },
    )
    email = serializers.EmailField(
        required=False,
        allow_null=True,
        allow_blank=True,
        validators=[
            UniqueValidator(
                queryset=User.objects.all(),
                message="این ایمیل قبلاً ثبت شده است.",
            )
        ],
        error_messages={
            "invalid": "فرمت ایمیل معتبر نیست.",
        },
    )
    job = serializers.PrimaryKeyRelatedField(
        queryset=Job.objects.all(),
        allow_null=True,
        required=False,
        help_text="Optional. Job ID associated with the user. Can be null."
    )

    job_detail = serializers.SerializerMethodField()

    class Meta:
        model = User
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
            'password': {
                'write_only': True,
                'min_length': 5,
                'error_messages': {
                    'required': 'رمز عبور الزامی است.',
                    'blank': 'رمز عبور نمی‌تواند خالی باشد.',
                    'min_length': 'رمز عبور باید حداقل ۵ کاراکتر باشد.',
                },
            },
            'job_detail': {'read_only': True},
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
        return User.objects.create_user(**validated_data)

    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        user = super().update(instance, validated_data)

        if password:
            user.set_password(password)
            user.save()

        return user


class RequestOTPSerializer(serializers.Serializer):
    phonenumber = serializers.CharField(
        error_messages={
            "required": "شماره تلفن الزامی است.",
            "blank": "شماره تلفن نمی‌تواند خالی باشد.",
        },
    )


class VerifyOTPSerializer(serializers.Serializer):
    phonenumber = serializers.CharField(
        error_messages={
            "required": "شماره تلفن الزامی است.",
            "blank": "شماره تلفن نمی‌تواند خالی باشد.",
        },
    )
    otp = serializers.CharField(
        error_messages={
            "required": "کد تأیید الزامی است.",
            "blank": "کد تأیید نمی‌تواند خالی باشد.",
        },
    )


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
