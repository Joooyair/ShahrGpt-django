from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework.test import APIClient
from rest_framework import status
from job.models import Job

CREATE_JOB_URL = reverse('job:create')

def create_user(**params):
    return get_user_model().objects.create_user(**params)

def create_superuser(**params):
    user = create_user(**params)
    user.is_staff = True
    user.is_superuser = True
    user.save()

    return user

class PublicjApiTests(TestCase):
    pass

class PrivateUserApiTests(TestCase):
    def setUp(self):
        super().setUp()
        jobObj = Job.objects.create()
        self.MANAGE_JOB_URL = reverse('job:job', args=[jobObj.id])

        create_superuser(**{'phonenumber':'09123456789','password':'adminpass123','name':'Admin',})

        self.payload ={
            'phonenumber':'09101010101',
            'password':'testpass123',
            'name':'Test Name',
            'surename': 'Test Surename'
        }
        create_user(**self.payload)
        self.client = APIClient()

        # Obtain JWT access token
        token_response = self.client.post(
            reverse('user:token_obtain_pair'),
            data={'phonenumber': '09101010101', 'password': 'testpass123'},
            format='json'
        )
        self.assertEqual(token_response.status_code, status.HTTP_200_OK)
        self.access = token_response.data['access']

        self.Jobdata ={
            "occupation": "Engineer",
            "description": "text",
            "is_active": True
        }

    def test_unauthenticated_user_canNOT_create_job(self):
        response = self.client.post(CREATE_JOB_URL, data= self.Jobdata)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_authenticated_user_canNOT_create_job(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")
        response = self.client.post(CREATE_JOB_URL, data= self.Jobdata)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_only_admin_can_create_job(self):

        # Obtain JWT access token
        token_response = self.client.post(
            reverse('user:token_obtain_pair'),
            data={'phonenumber': '09123456789', 'password': 'adminpass123'},
            format='json'
        )
        self.assertEqual(token_response.status_code, status.HTTP_200_OK)
        self.access = token_response.data['access']
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")

        response = self.client.post(CREATE_JOB_URL, data= self.Jobdata)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['occupation'], 'Engineer')
        self.assertEqual(response.data['description'], 'text')
        self.assertEqual(response.data['is_active'], True)

    def test_unauthenticated_user_canNOT_manage_job_detail(self):
        response = self.client.put(self.MANAGE_JOB_URL, data= self.Jobdata)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        response = self.client.get(self.MANAGE_JOB_URL)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


    def test_authenticated_user_canNOT_manage_job_detail(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")
        response = self.client.patch(
            self.MANAGE_JOB_URL,
            data= self.Jobdata,
            format = 'json'
            )  
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        response = self.client.get(self.MANAGE_JOB_URL)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


    def test_only_admin_can_manage_job(self):

        # Obtain JWT access token
        token_response = self.client.post(
            reverse('user:token_obtain_pair'),
            data={'phonenumber': '09123456789', 'password': 'adminpass123'},
            format='json'
        )
        self.assertEqual(token_response.status_code, status.HTTP_200_OK)
        self.access = token_response.data['access']
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")
        response = self.client.post(CREATE_JOB_URL, data= self.Jobdata)

        data= {
            "occupation": "mechanic",
            "description": "description",
            "is_active": False
        }

        response = self.client.patch(
            self.MANAGE_JOB_URL,
            data= data,
            format = 'json'
            )  
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['occupation'], 'mechanic')
        self.assertEqual(response.data['description'], 'description')
        self.assertEqual(response.data['is_active'], False)

        response = self.client.get(self.MANAGE_JOB_URL)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, data)
