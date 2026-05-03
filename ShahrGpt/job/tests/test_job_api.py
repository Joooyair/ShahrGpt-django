from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework.test import APIClient
from rest_framework import status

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

        self.data ={
            "occupation": "Engineer",
            "description": "text",
            "is_active": True
        }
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

    def test_unauthenticated_user_cant_create_job(self):
        response = self.client.post(reverse('job:create'), data= self.data)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_authenticated_user_cant_create_job(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")
        response = self.client.post(reverse('job:create'), data= self.data)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_only_admin_user_can_create_job(self):
        self.payload ={
        'phonenumber':'09123456789',
        'password':'adminpass123',
        'name':'Admin',
        }
        create_superuser(**self.payload)

        # Obtain JWT access token
        token_response = self.client.post(
            reverse('user:token_obtain_pair'),
            data={'phonenumber': '09123456789', 'password': 'adminpass123'},
            format='json'
        )
        self.assertEqual(token_response.status_code, status.HTTP_200_OK)
        self.access = token_response.data['access']
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")

        response = self.client.post(reverse('job:create'), data= self.data)
        self.assertEqual(response.data['occupation'], 'Engineer')
        self.assertEqual(response.data['description'], 'text')
        self.assertEqual(response.data['is_active'], True)

    

    def test_unauthenticated_user_cant_edit_job_detail(self):
        # response = self.client.put(reverse('job:'), data= self.payload)
        # self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.fail("finish the tests")
    
    def test_authenticated_user_can_edit_user_detail(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")
        response = self.client.patch(
            reverse('user:me'),
            data={
                'phonenumber': '09101010101',
                'password' : 'alteredPass123',
                'email' : 'test@example.com',
                'name': 'New Name',
                'surename': 'New Surename'
            },
            format = 'json'
            )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        user = get_user_model().objects.get(id=1)
        self.assertEqual(user.phonenumber, '09101010101')
        self.assertTrue(user.check_password('alteredPass123'))
        self.assertEqual(user.email, 'test@example.com')
        self.assertEqual(user.name, 'New Name')
        self.assertEqual(user.surename, 'New Surename')

