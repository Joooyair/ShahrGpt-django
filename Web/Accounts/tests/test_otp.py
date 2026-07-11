from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase
from unittest.mock import AsyncMock, patch

User = get_user_model()

class OTPAPITests(APITestCase):
    def setUp(self):
        self.phonenumber = "09123456789"
        self.otp = "123456"

        self.request_url = reverse("Accounts:request-otp")
        self.verify_url = reverse("Accounts:verify-otp")

    @patch("Accounts.services.external_services.send_sms", new_callable=AsyncMock)
    @patch("Accounts.services.internal_services.generate_and_save_otp")
    def test_request_otp_success(self, mock_generate_and_save_otp, mock_send_sms):
        mock_generate_and_save_otp.return_value = self.otp

        res = self.client.post(self.request_url, {"phonenumber": self.phonenumber}, format="json")

        self.assertEqual(res.status_code, 200)

        mock_generate_and_save_otp.assert_called_once()
        mock_generate_and_save_otp.assert_called_once_with(self.phonenumber)
        mock_send_sms.assert_called_once_with(self.phonenumber, self.otp)

        self.assertEqual(res.json(), {"message": "OTP sent"})

    def test_request_otp_missing_phone(self):
        res = self.client.post(self.request_url, {}, format="json")
        self.assertEqual(res.status_code, 400)

    @patch("Accounts.services.internal_services.verify_otp")
    def test_verify_otp_success_returns_tokens(self, mock_verify):
        mock_verify.return_value = True

        # Ensure user does not exist first
        User.objects.filter(phonenumber=self.phonenumber).delete()

        res = self.client.post(self.verify_url, {
            "phonenumber": self.phonenumber,
            "otp": self.otp
        }, format="json")

        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertIn("access", body)
        self.assertIn("refresh", body)

        # user should exist now
        self.assertTrue(User.objects.filter(phonenumber=self.phonenumber).exists())

    @patch("Accounts.services.internal_services.verify_otp")
    def test_verify_otp_invalid_returns_401(self, mock_verify):
        from Accounts.services.exceptions import InvalidOTPError

        mock_verify.side_effect = InvalidOTPError()

        res = self.client.post(self.verify_url, {
            "phonenumber": self.phonenumber,
            "otp": "000000"
        }, format="json")

        self.assertEqual(res.status_code, 401)
        self.assertEqual(
            res.json()["detail"],
            "کد یکبار مصرف وارد شده درست نیست.",
        )
