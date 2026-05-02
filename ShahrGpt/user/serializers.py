from django.contrib.auth import get_user_model
from rest_framework import serializers
from core.models import Job

class UserSerializer(serializers.ModelSerializer):
    job = serializers.PrimaryKeyRelatedField(
        queryset=Job.objects.all(),
        allow_null=True,
        required=False,
    )

    class Meta:
        model = get_user_model()
        fields = ['phonenumber','email', 'password', 'job','name', 'surename']
        extra_kwargs = {
            'password': {'write_only':True, 'min_length': 5},
        }

    def create(self, validated_data):
        return get_user_model().objects.create_user(**validated_data)
    
    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)    
        user = super().update(instance, validated_data)  

        if password:
            user.set_password(password)    
            user.save()

        return user