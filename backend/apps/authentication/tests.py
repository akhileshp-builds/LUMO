"""Authentication system integration tests."""

import re
from datetime import timedelta

from django.conf import settings
from django.core import mail
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from apps.users.models import CustomUser


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class AuthenticationFlowTests(APITestCase):
    """Verify registration, login, logout, protected routes, reset, and expiration flows."""

    def setUp(self):
        self.register_url = reverse("v1:auth-register")
        self.login_url = reverse("v1:auth-login")
        self.logout_url = reverse("v1:auth-logout")
        self.refresh_url = reverse("v1:auth-refresh")
        self.me_url = reverse("v1:auth-me")
        self.csrf_url = reverse("v1:auth-csrf")
        self.reset_request_url = reverse("v1:auth-password-reset")
        self.reset_confirm_url = reverse("v1:auth-password-reset-confirm")

    def test_successful_registration_sets_httponly_cookies_and_hashes_password(self):
        response = self.client.post(
            self.register_url,
            {
                "full_name": "Alex Rivera",
                "email": "Alex.Rivera@Example.com",
                "password": "StrongPassword123!",
                "confirm_password": "StrongPassword123!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data["success"])
        user_data = response.data["data"]["user"]
        self.assertEqual(user_data["email"], "alex.rivera@example.com")
        self.assertEqual(user_data["full_name"], "Alex Rivera")
        self.assertNotIn("access_token", response.data["data"])
        self.assertNotIn("refresh_token", response.data["data"])

        access_cookie = response.cookies[settings.AUTH_ACCESS_COOKIE_NAME]
        refresh_cookie = response.cookies[settings.AUTH_REFRESH_COOKIE_NAME]
        self.assertTrue(access_cookie["httponly"])
        self.assertTrue(refresh_cookie["httponly"])

        user = CustomUser.objects.get(email="alex.rivera@example.com")
        self.assertNotEqual(user.password, "StrongPassword123!")
        self.assertTrue(user.check_password("StrongPassword123!"))

    def test_duplicate_registration_is_rejected_case_insensitively(self):
        CustomUser.objects.create_user(
            email="alex@example.com",
            password="StrongPassword123!",
            full_name="Alex Rivera",
        )

        response = self.client.post(
            self.register_url,
            {
                "full_name": "Alex Two",
                "email": "ALEX@example.com",
                "password": "StrongPassword123!",
                "confirm_password": "StrongPassword123!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertFalse(response.data["success"])
        self.assertEqual(response.data["error"]["code"], "EMAIL_ALREADY_EXISTS")

    def test_invalid_email_is_rejected(self):
        response = self.client.post(
            self.register_url,
            {
                "full_name": "Alex Rivera",
                "email": "not-an-email",
                "password": "StrongPassword123!",
                "confirm_password": "StrongPassword123!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["error"]["code"], "VALIDATION_ERROR")
        self.assertIn("email", response.data["error"]["details"])

    def test_weak_password_is_rejected(self):
        response = self.client.post(
            self.register_url,
            {
                "full_name": "Alex Rivera",
                "email": "weak@example.com",
                "password": "123",
                "confirm_password": "123",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["error"]["code"], "VALIDATION_ERROR")
        self.assertIn("password", response.data["error"]["details"])

    def test_successful_login_and_protected_route_access(self):
        user = CustomUser.objects.create_user(
            email="login@example.com",
            password="StrongPassword123!",
            full_name="Login User",
        )

        login_response = self.client.post(
            self.login_url,
            {"email": "LOGIN@example.com", "password": "StrongPassword123!"},
            format="json",
        )
        self.assertEqual(login_response.status_code, status.HTTP_200_OK)
        self.assertEqual(login_response.data["data"]["user"]["email"], "login@example.com")

        user.refresh_from_db()
        self.assertIsNotNone(user.last_login)

        me_response = self.client.get(self.me_url)
        self.assertEqual(me_response.status_code, status.HTTP_200_OK)
        self.assertEqual(me_response.data["data"]["user"]["id"], str(user.id))

    def test_incorrect_credentials_and_suspended_account_rejected(self):
        user = CustomUser.objects.create_user(
            email="blocked@example.com",
            password="StrongPassword123!",
            full_name="Blocked User",
        )

        bad_pass = self.client.post(
            self.login_url,
            {"email": "blocked@example.com", "password": "WrongPassword999!"},
            format="json",
        )
        self.assertEqual(bad_pass.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(bad_pass.data["error"]["code"], "AUTHENTICATION_FAILED")

        user.account_status = CustomUser.AccountStatus.SUSPENDED
        user.save()

        suspended_resp = self.client.post(
            self.login_url,
            {"email": "blocked@example.com", "password": "StrongPassword123!"},
            format="json",
        )
        self.assertEqual(suspended_resp.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(suspended_resp.data["error"]["code"], "ACCOUNT_SUSPENDED")

    def test_unauthenticated_protected_route_returns_401(self):
        response = self.client.get(self.me_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(response.data["error"]["code"], "AUTHENTICATION_FAILED")

    def test_csrf_enforced_on_cookie_auth_endpoints(self):
        csrf_client = APIClient(enforce_csrf_checks=True)
        CustomUser.objects.create_user(
            email="csrf@example.com",
            password="StrongPassword123!",
            full_name="CSRF User",
        )

        # Missing CSRF token -> 403 Forbidden
        blocked = csrf_client.post(
            self.login_url,
            {"email": "csrf@example.com", "password": "StrongPassword123!"},
            format="json",
        )
        self.assertEqual(blocked.status_code, status.HTTP_403_FORBIDDEN)

        # Obtain CSRF token and send X-CSRFToken header -> 200 OK
        csrf_resp = csrf_client.get(self.csrf_url)
        self.assertEqual(csrf_resp.status_code, status.HTTP_200_OK)
        csrf_token = csrf_resp.data["data"]["csrf_token"]

        allowed = csrf_client.post(
            self.login_url,
            {"email": "csrf@example.com", "password": "StrongPassword123!"},
            format="json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        self.assertEqual(allowed.status_code, status.HTTP_200_OK)

    def test_logout_clears_cookies_and_blacklists_refresh_token(self):
        CustomUser.objects.create_user(
            email="logout@example.com",
            password="StrongPassword123!",
            full_name="Logout User",
        )
        self.client.post(
            self.login_url,
            {"email": "logout@example.com", "password": "StrongPassword123!"},
            format="json",
        )

        logout_resp = self.client.post(self.logout_url)
        self.assertEqual(logout_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(logout_resp.cookies[settings.AUTH_ACCESS_COOKIE_NAME].value, "")
        self.assertEqual(logout_resp.cookies[settings.AUTH_REFRESH_COOKIE_NAME].value, "")

        me_after_logout = self.client.get(self.me_url)
        self.assertEqual(me_after_logout.status_code, status.HTTP_401_UNAUTHORIZED)

        refresh_after_logout = self.client.post(self.refresh_url)
        self.assertEqual(refresh_after_logout.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_password_reset_flow_and_session_invalidation(self):
        user = CustomUser.objects.create_user(
            email="reset@example.com",
            password="OldPassword123!",
            full_name="Reset User",
        )
        # Active session before password reset
        self.client.post(
            self.login_url,
            {"email": "reset@example.com", "password": "OldPassword123!"},
            format="json",
        )
        old_access = self.client.cookies[settings.AUTH_ACCESS_COOKIE_NAME].value

        # Non-existent email still returns generic 200 without sending email
        unknown_resp = self.client.post(
            self.reset_request_url,
            {"email": "nobody@example.com"},
            format="json",
        )
        self.assertEqual(unknown_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 0)

        # Valid user sends reset email
        req_resp = self.client.post(
            self.reset_request_url,
            {"email": "reset@example.com"},
            format="json",
        )
        self.assertEqual(req_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 1)

        match = re.search(r"uid=([^&\s]+)&token=([^\s]+)", mail.outbox[0].body)
        self.assertIsNotNone(match)
        uid, token = match.group(1), match.group(2)

        confirm_resp = self.client.post(
            self.reset_confirm_url,
            {
                "uid": uid,
                "token": token,
                "new_password": "NewStrongPassword456!",
                "confirm_password": "NewStrongPassword456!",
            },
            format="json",
        )
        self.assertEqual(confirm_resp.status_code, status.HTTP_200_OK)

        user.refresh_from_db()
        self.assertTrue(user.check_password("NewStrongPassword456!"))
        self.assertEqual(user.token_version, 2)

        # Old access token is invalidated due to token_version bump
        self.client.cookies[settings.AUTH_ACCESS_COOKIE_NAME] = old_access
        old_session_resp = self.client.get(self.me_url)
        self.assertEqual(old_session_resp.status_code, status.HTTP_401_UNAUTHORIZED)

        # Reset token cannot be reused
        reuse_resp = self.client.post(
            self.reset_confirm_url,
            {
                "uid": uid,
                "token": token,
                "new_password": "AnotherPassword789!",
                "confirm_password": "AnotherPassword789!",
            },
            format="json",
        )
        self.assertEqual(reuse_resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(reuse_resp.data["error"]["code"], "INVALID_TOKEN")

        # Login succeeds with new password
        relogin = self.client.post(
            self.login_url,
            {"email": "reset@example.com", "password": "NewStrongPassword456!"},
            format="json",
        )
        self.assertEqual(relogin.status_code, status.HTTP_200_OK)

    def test_session_expiration_and_refresh_rotation(self):
        user = CustomUser.objects.create_user(
            email="refresh@example.com",
            password="StrongPassword123!",
            full_name="Refresh User",
        )
        self.client.post(
            self.login_url,
            {"email": "refresh@example.com", "password": "StrongPassword123!"},
            format="json",
        )

        # Simulate expired access token while refresh cookie remains valid
        expired_access = AccessToken.for_user(user)
        expired_access["token_version"] = user.token_version
        expired_access.set_exp(lifetime=-timedelta(minutes=5))
        self.client.cookies[settings.AUTH_ACCESS_COOKIE_NAME] = str(expired_access)

        expired_resp = self.client.get(self.me_url)
        self.assertEqual(expired_resp.status_code, status.HTTP_401_UNAUTHORIZED)

        # Refresh endpoint rotates refresh cookie and issues valid access cookie
        old_refresh = self.client.cookies[settings.AUTH_REFRESH_COOKIE_NAME].value
        refresh_resp = self.client.post(self.refresh_url)
        self.assertEqual(refresh_resp.status_code, status.HTTP_200_OK)
        new_refresh = refresh_resp.cookies[settings.AUTH_REFRESH_COOKIE_NAME].value
        self.assertNotEqual(old_refresh, new_refresh)

        me_after_refresh = self.client.get(self.me_url)
        self.assertEqual(me_after_refresh.status_code, status.HTTP_200_OK)

        # Replaying rotated (blacklisted) old refresh token fails
        self.client.cookies[settings.AUTH_REFRESH_COOKIE_NAME] = old_refresh
        replay_resp = self.client.post(self.refresh_url)
        self.assertEqual(replay_resp.status_code, status.HTTP_401_UNAUTHORIZED)

        # Expired refresh token fails
        expired_refresh = RefreshToken.for_user(user)
        expired_refresh["token_version"] = user.token_version
        expired_refresh.set_exp(lifetime=-timedelta(days=1))
        self.client.cookies[settings.AUTH_REFRESH_COOKIE_NAME] = str(expired_refresh)
        expired_refresh_resp = self.client.post(self.refresh_url)
        self.assertEqual(expired_refresh_resp.status_code, status.HTTP_401_UNAUTHORIZED)
