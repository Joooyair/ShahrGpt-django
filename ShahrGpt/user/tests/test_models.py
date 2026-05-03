from django.test import TestCase
from django.contrib.auth import get_user_model
from django.db import IntegrityError

class ModelTests(TestCase):
    def test_create_user_with_phonenumber_successful(self):
        phonenumber = '12345678911'
        email = 'test@example.com'
        password = 'testpass123'
        user = get_user_model().objects.create_user(
            phonenumber = phonenumber,
            email = email,
            password = password
        )

        self.assertEqual(user.email, email)
        self.assertTrue(user.check_password(password))

    def test_new_user_email_with_email_normalized(self):
        sample_emails = [
            ['test1@EXAMPLE.COM', 'test1@example.com'],
            ['test2@EXAMPLE.com', 'test2@example.com'],
            ['TEST3@EXAMPLE.COM', 'test3@example.com']
        ]
        for i, (email, expected) in enumerate(sample_emails):
            user = get_user_model().objects.create_user(phonenumber=f'{i}',email = email, password='sample123')
            self.assertEqual(user.email, expected)

    def test_new_user_without_phonenumber_raises_error(self):
        with self.assertRaises(ValueError):
            get_user_model().objects.create_user(phonenumber='', password='sample123')

    def test_create_super_user(self):
        user = get_user_model().objects.create_superuser(
            '09123456789',
            'test1234'
        )

        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)

    def test_create_new_user_with_already_existing_email_fails(self):
        get_user_model().objects.create_user(
                phonenumber='09123456789',
                email='duplicated@example.com',
                password='sample123',
        )

        with self.assertRaises(IntegrityError):
            get_user_model().objects.create_user(
                phonenumber='09987654321',
                email='duplicated@example.com',
                password='sample123',
                )
            