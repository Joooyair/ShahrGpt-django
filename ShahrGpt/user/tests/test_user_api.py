from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework.test import APIClient
from rest_framework import status

CREATE_USER_URL = reverse('user:create')

def create_user(**params):
    return get_user_model().objects.create_user(**params)

class PublicUserApiTests(TestCase):

    def setUp(self):
        self.client = APIClient()
    
    def test_create_user_successful(self):
        payload ={
            'email':'test@example.com',
            'password':'testpass1234',
            'name':'Test Name',
        }
        response = self.client.post(CREATE_USER_URL, payload)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        user = get_user_model().objects.get(email = payload['email'])
        self.assertTrue(user.check_password(payload['password']))
        self.assertNotIn('password',response.data)

    def test_user_with_email_exists_error(self):
        payload ={
            'email':'test@example.com',
            'password':'testpass1234',
            'name':'Test Name',
        }
        create_user(**payload)
        response = self.client.post(CREATE_USER_URL, payload)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_password_too_short_error(self):
        payload ={
            'email':'test@example.com',
            'password':'p23',
            'name':'Test Name',
        }
        response = self.client.post(CREATE_USER_URL, payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        user_exists = get_user_model().objects.filter(email = payload['email']).exists()
        self.assertFalse(user_exists)

class PrivateUserApiTests(TestCase):
    def setUp(self):
        super().setUp()
        payload ={
            'email':'test@example.com',
            'password':'testpass123',
            'name':'Test Name',
        }
        create_user(**payload)
        self.client = APIClient()

        # Obtain JWT access token
        token_response = self.client.post(
            reverse('user:token_obtain_pair'),
            data={'email': 'test@example.com', 'password': 'testpass123'},
            format='json'
        )
        self.assertEqual(token_response.status_code, status.HTTP_200_OK)
        self.access = token_response.data['access']

    def test_unauthenticated_user_cant_access_user_detail_endpoint(self):
        response = self.client.get(reverse('user:me'))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_authenticated_user_can_see_user_detail(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")
        response = self.client.get(reverse('user:me'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_authenticated_user_retrieves_correct_info(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")
        response = self.client.get(reverse('user:me'))
        self.assertEqual(response.data['email'], 'test@example.com')
        self.assertEqual(response.data['name'], 'Test Name')

    def test_unauthenticated_user_cant_edit_user_detail(self):
        response = self.client.put(reverse('user:me'))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_authenticated_user_can_edit_user_detail(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")
        response = self.client.patch(
            reverse('user:me'),
            data={
                'email': 'alteredEmail@example.com',
                'password' : 'alteredPass123',
                "name": "New Name",
            },
            format = 'json'
            )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        user = get_user_model().objects.get(id=1)
        self.assertEqual(user.email, 'alteredEmail@example.com')
        self.assertEqual(user.name, 'New Name')
        self.assertTrue(user.check_password('alteredPass123'))

