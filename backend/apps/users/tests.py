"""Integration tests for user profile, settings, theme persistence, and password change."""

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.users.models import CustomUser


class ProfileAndSettingsTests(APITestCase):
    """Verify profile management, settings persistence, theme storage, and password change."""

    def setUp(self):
        self.user = CustomUser.objects.create_user(
            email="profile@example.com",
            password="StrongPassword123!",
            full_name="Original Name",
        )
        self.me_url = reverse("v1:user-me")
        self.settings_url = reverse("v1:user-settings")
        self.password_change_url = reverse("v1:auth-password-change")
        self.login_url = reverse("v1:auth-login")

    def _login(self, password: str = "StrongPassword123!"):
        return self.client.post(
            self.login_url,
            {"email": "profile@example.com", "password": password},
            format="json",
        )

    def test_authentication_required_for_profile_settings_and_password_change(self):
        self.assertEqual(self.client.get(self.me_url).status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(
            self.client.patch(self.me_url, {"full_name": "Test"}, format="json").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.get(self.settings_url).status_code, status.HTTP_401_UNAUTHORIZED
        )
        self.assertEqual(
            self.client.patch(self.settings_url, {"theme": "dark"}, format="json").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.post(
                self.password_change_url,
                {
                    "current_password": "StrongPassword123!",
                    "new_password": "NewStrongPassword456!",
                    "confirm_password": "NewStrongPassword456!",
                },
                format="json",
            ).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_profile_retrieval_and_permitted_update_only(self):
        self._login()

        get_resp = self.client.get(self.me_url)
        self.assertEqual(get_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(get_resp.data["data"]["full_name"], "Original Name")
        self.assertEqual(get_resp.data["data"]["email"], "profile@example.com")
        self.assertIn("created_at", get_resp.data["data"])

        # Attempting to alter restricted fields leaves them unchanged
        patch_resp = self.client.patch(
            self.me_url,
            {
                "full_name": "Alex Updated",
                "role": "super_admin",
                "account_status": "suspended",
                "email": "hijack@example.com",
            },
            format="json",
        )
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_resp.data["data"]["full_name"], "Alex Updated")
        self.assertEqual(patch_resp.data["data"]["role"], "user")
        self.assertEqual(patch_resp.data["data"]["account_status"], "active")
        self.assertEqual(patch_resp.data["data"]["email"], "profile@example.com")

        # Short/blank full_name rejected
        bad_resp = self.client.patch(self.me_url, {"full_name": "A"}, format="json")
        self.assertEqual(bad_resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_settings_retrieval_update_and_theme_persistence(self):
        self._login()

        get_resp = self.client.get(self.settings_url)
        self.assertEqual(get_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(get_resp.data["data"]["theme"], "system")

        patch_resp = self.client.patch(
            self.settings_url,
            {
                "theme": "dark",
                "temperature": "0.40",
                "max_tokens": 2048,
                "stream_responses": False,
                "system_prompt": "Keep answers concise.",
            },
            format="json",
        )
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_resp.data["data"]["theme"], "dark")
        self.assertEqual(patch_resp.data["data"]["temperature"], "0.40")
        self.assertEqual(patch_resp.data["data"]["max_tokens"], 2048)
        self.assertFalse(patch_resp.data["data"]["stream_responses"])
        self.assertEqual(patch_resp.data["data"]["system_prompt"], "Keep answers concise.")

        # Re-fetch confirms PostgreSQL persistence
        refetch = self.client.get(self.settings_url)
        self.assertEqual(refetch.data["data"]["theme"], "dark")
        self.assertEqual(refetch.data["data"]["max_tokens"], 2048)

        # Invalid theme or unsupported model rejected
        bad_theme = self.client.patch(self.settings_url, {"theme": "neon"}, format="json")
        self.assertEqual(bad_theme.status_code, status.HTTP_400_BAD_REQUEST)
        bad_model = self.client.patch(
            self.settings_url, {"preferred_model": "nonexistent-model"}, format="json"
        )
        self.assertEqual(bad_model.status_code, status.HTTP_400_BAD_REQUEST)

    def test_password_change_rotates_cookies_and_invalidates_prior_sessions(self):
        login_resp = self._login()
        old_access = login_resp.cookies["lumo_access_token"].value

        # Wrong current password rejected
        wrong_resp = self.client.post(
            self.password_change_url,
            {
                "current_password": "WrongPassword123!",
                "new_password": "NewStrongPassword456!",
                "confirm_password": "NewStrongPassword456!",
            },
            format="json",
        )
        self.assertEqual(wrong_resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("current_password", wrong_resp.data["error"]["details"])

        # Valid password change succeeds and rotates cookies
        ok_resp = self.client.post(
            self.password_change_url,
            {
                "current_password": "StrongPassword123!",
                "new_password": "NewStrongPassword456!",
                "confirm_password": "NewStrongPassword456!",
            },
            format="json",
        )
        self.assertEqual(ok_resp.status_code, status.HTTP_200_OK)

        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NewStrongPassword456!"))
        self.assertEqual(self.user.token_version, 2)

        # Current rotated session remains valid
        self.assertEqual(self.client.get(self.me_url).status_code, status.HTTP_200_OK)

        # Prior token from before password change is rejected
        self.client.cookies["lumo_access_token"] = old_access
        self.assertEqual(self.client.get(self.me_url).status_code, status.HTTP_401_UNAUTHORIZED)

        # New password works for fresh login
        relogin = self._login(password="NewStrongPassword456!")
        self.assertEqual(relogin.status_code, status.HTTP_200_OK)
