from rest_framework import generics
from rest_framework.permissions import IsAdminUser
from drf_spectacular.utils import extend_schema, OpenApiExample

from Job.api.serializers import JobSerializer
from Job.models import Job

@extend_schema(
    examples=[
        OpenApiExample(
            "Valid inputs",
            value={
                "occupation": "Engineer",
                "description": "text",
                'is_active':True
                }
        )
    ],
)    
class JobListView(generics.ListCreateAPIView):
    permission_classes = [IsAdminUser]
    serializer_class = JobSerializer
    queryset = Job.objects.all()

class ManageJobView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAdminUser]
    serializer_class = JobSerializer
    queryset = Job.objects.all()

