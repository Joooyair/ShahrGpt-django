from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from unittest.mock import AsyncMock, patch

from Accounts.services.exceptions import InvalidOTPError, SignupCacheNotFound

User = get_user_model()


class CreateUserOTPFlowTests(APITestCase):
    def setUp(self):
        self.request_url = reverse("Accounts:create-request-otp")
        self.verify_url = reverse("Accounts:create-verify-otp")
        self.payload = {
            "phonenumber": "09101010101",
            "password": "testpass1234",
            "first_name": "Test",
            "last_name": "User",
        }
        self.otp = "123456"

    @patch("Accounts.services.external_services.send_sms", new_callable=AsyncMock)
    @patch(
        "Accounts.services.internal_services.generate_and_save_otp",
        return_value="123456",
    )
    def test_request_caches_credentials_and_sends_otp(
        self,
        mock_generate_otp,
        mock_send_sms,
    ):
        res = self.client.post(self.request_url, self.payload, format="json")

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data, {"message": "OTP sent"})
        mock_generate_otp.assert_called_once()
        mock_send_sms.assert_called_once_with(self.payload["phonenumber"], self.otp)
        self.assertFalse(
            User.objects.filter(phonenumber=self.payload["phonenumber"]).exists()
        )

    @patch("Accounts.services.external_services.send_sms", new_callable=AsyncMock)
    def test_verify_creates_user_from_cache(self, mock_send_sms):
        with patch(
            "Accounts.services.internal_services.generate_and_save_otp",
            return_value=self.otp,
        ), patch(
            "Accounts.services.internal_services.verify_otp",
            return_value=True,
        ):
            start = self.client.post(self.request_url, self.payload, format="json")
            self.assertEqual(start.status_code, status.HTTP_200_OK)

            verify = self.client.post(
                self.verify_url,
                {
                    "phonenumber": self.payload["phonenumber"],
                    "otp": self.otp,
                },
                format="json",
            )

        self.assertEqual(verify.status_code, status.HTTP_201_CREATED)
        self.assertIn("access", verify.data)
        self.assertIn("refresh", verify.data)

        user = User.objects.get(phonenumber=self.payload["phonenumber"])
        self.assertTrue(user.check_password(self.payload["password"]))
        self.assertEqual(user.first_name, "Test")

    @patch(
        "Accounts.services.internal_services.create_user_from_signup_cache",
        side_effect=SignupCacheNotFound(),
    )
    def test_verify_without_cache_fails(self, mock_complete):
        res = self.client.post(
            self.verify_url,
            {"phonenumber": "09101010101", "otp": "123456"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    @patch(
        "Accounts.services.internal_services.create_user_from_signup_cache",
        side_effect=InvalidOTPError(),
    )
    def test_verify_invalid_otp_fails(self, mock_complete):
        res = self.client.post(
            self.verify_url,
            {"phonenumber": "09101010101", "otp": "000000"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_request_rejects_existing_phonenumber(self):
        User.objects.create_user(
            phonenumber=self.payload["phonenumber"],
            password=self.payload["password"],
        )
        res = self.client.post(self.request_url, self.payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(
            res.data["phonenumber"],
            ["کاربری با این شماره تلفن قبلاً ثبت شده است."],
        )
