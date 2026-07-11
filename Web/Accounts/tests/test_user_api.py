from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework.test import APIClient
from rest_framework import status


def create_user(**params):
    return get_user_model().objects.create_user(**params)


class PrivateUserApiTests(TestCase):
    def setUp(self):
        super().setUp()
        self.payload = {
            'phonenumber': '09101010101',
            'password': 'testpass123',
            'first_name': 'Test Name',
            'last_name': 'Test last name',
        }
        self.user = create_user(**self.payload)
        self.client = APIClient()

        token_response = self.client.post(
            reverse('Accounts:login'),
            data={'phonenumber': '09101010101', 'password': 'testpass123'},
            format='json',
        )
        self.assertEqual(token_response.status_code, status.HTTP_200_OK)
        self.access = token_response.data['access']

    def test_unauthenticated_user_cant_access_user_detail_endpoint(self):
        response = self.client.get(reverse('Accounts:me'))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_authenticated_user_can_see_user_detail(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")
        response = self.client.get(reverse('Accounts:me'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_authenticated_user_retrieves_correct_info(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")
        response = self.client.get(reverse('Accounts:me'))
        self.assertEqual(response.data['phonenumber'], '09101010101')
        self.assertEqual(response.data['first_name'], 'Test Name')

    def test_unauthenticated_user_cant_edit_user_detail(self):
        response = self.client.put(reverse('Accounts:me'), data=self.payload)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_authenticated_user_can_edit_user_detail(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")
        response = self.client.patch(
            reverse('Accounts:me'),
            data={
                'phonenumber': '09101010101',
                'password': 'alteredPass123',
                'email': 'test@example.com',
                'first_name': 'New Name',
                'last_name': 'New last name',
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.user.refresh_from_db()
        self.assertEqual(self.user.phonenumber, '09101010101')
        self.assertTrue(self.user.check_password('alteredPass123'))
        self.assertEqual(self.user.email, 'test@example.com')
        self.assertEqual(self.user.first_name, 'New Name')
        self.assertEqual(self.user.last_name, 'New last name')
