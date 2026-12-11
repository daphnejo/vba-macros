import re
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from . import services

User = get_user_model()


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class RegistrationFlowTests(TestCase):
    password = "Str0ng-Passw0rd!"

    def _start(self, email="new.user@example.com"):
        response = self.client.post(reverse("register_email"), {"email": email})
        self.assertRedirects(response, reverse("register_name"))
        response = self.client.post(reverse("register_name"), {"first_name": "Ali", "last_name": "Valiyev"})
        self.assertRedirects(response, reverse("register_password"))
        response = self.client.post(
            reverse("register_password"), {"password1": self.password, "password2": self.password}
        )
        self.assertRedirects(response, reverse("register_verify"))

    def _sent_code(self):
        self.assertTrue(mail.outbox, "no verification e-mail was sent")
        return re.search(r"\b(\d{6})\b", mail.outbox[-1].body).group(1)

    def test_full_registration_flow_creates_verified_user(self):
        self._start()
        response = self.client.get(reverse("register_verify"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)

        response = self.client.post(reverse("register_verify"), {"code": self._sent_code()})
        self.assertRedirects(response, reverse("register_complete"), fetch_redirect_response=False)

        response = self.client.get(reverse("register_complete"))
        self.assertEqual(response.status_code, 200)
        user = User.objects.get(email="new.user@example.com")
        self.assertEqual(user.first_name, "Ali")
        self.assertTrue(user.check_password(self.password))
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)
        # The raw password must never be kept in the session.
        self.assertNotIn("password", self.client.session)
        self.assertNotIn(services.SESSION_PASSWORD_HASH, self.client.session)

    def test_session_never_contains_raw_password(self):
        self._start()
        session_values = [str(v) for v in self.client.session.values()]
        self.assertNotIn(self.password, session_values)

    def test_complete_without_verification_does_not_create_user(self):
        self._start()
        response = self.client.get(reverse("register_complete"))
        self.assertRedirects(response, reverse("register_email"))
        self.assertFalse(User.objects.filter(email="new.user@example.com").exists())

    def test_wrong_code_is_rejected_without_resending(self):
        self._start()
        self.client.get(reverse("register_verify"))
        code = self._sent_code()
        wrong = "000000" if code != "000000" else "111111"
        response = self.client.post(reverse("register_verify"), {"code": wrong})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertFalse(User.objects.exists())

    def test_resend_generates_new_code(self):
        self._start()
        self.client.get(reverse("register_verify"))
        self.client.get(reverse("register_verify") + "?resend=1")
        self.assertEqual(len(mail.outbox), 2)

    def test_weak_password_is_rejected(self):
        self.client.post(reverse("register_email"), {"email": "weak@example.com"})
        self.client.post(reverse("register_name"), {"first_name": "A", "last_name": "B"})
        response = self.client.post(reverse("register_password"), {"password1": "12345678", "password2": "12345678"})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(services.SESSION_PASSWORD_HASH, self.client.session)

    def test_steps_require_email_in_session(self):
        for name in ("register_name", "register_password", "register_verify", "login_password"):
            response = self.client.get(reverse(name))
            self.assertRedirects(response, reverse("register_email"), msg_prefix=name)

    def test_invalid_email_is_rejected(self):
        response = self.client.post(reverse("register_email"), {"email": "not-an-email"})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(services.SESSION_EMAIL, self.client.session)

    @override_settings(EMAIL_BACKEND="account.tests.FailingEmailBackend")
    def test_email_failure_is_handled(self):
        self._start()
        response = self.client.get(reverse("register_verify"))
        self.assertEqual(response.status_code, 200)


class FailingEmailBackend:
    def __init__(self, *args, **kwargs):
        pass

    def send_messages(self, messages):
        raise OSError("SMTP down")


class LoginTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="user@example.com", password="Str0ng-Passw0rd!",
                                             first_name="A", last_name="B")

    def test_existing_email_goes_to_password_step(self):
        response = self.client.post(reverse("register_email"), {"email": "user@example.com"})
        self.assertRedirects(response, reverse("login_password"))

    def test_login_success_and_logout(self):
        self.client.post(reverse("register_email"), {"email": "user@example.com"})
        response = self.client.post(reverse("login_password"), {"password1": "Str0ng-Passw0rd!"})
        self.assertRedirects(response, reverse("home"))
        response = self.client.get(reverse("log_out"))
        self.assertRedirects(response, reverse("register_email"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_wrong_password(self):
        self.client.post(reverse("register_email"), {"email": "user@example.com"})
        response = self.client.post(reverse("login_password"), {"password1": "wrong"})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_authenticated_user_skips_email_page(self):
        self.client.force_login(self.user)
        self.assertRedirects(self.client.get(reverse("register_email")), reverse("home"))


class AuthPagesI18nTests(TestCase):
    def _get(self, lang):
        self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = lang
        return self.client.get(reverse("register_email"))

    def test_default_language_is_uzbek(self):
        response = self.client.get(reverse("register_email"))
        self.assertContains(response, '<html lang="uz"')
        self.assertContains(response, "Xush kelibsiz")

    def test_russian(self):
        response = self._get("ru")
        self.assertContains(response, '<html lang="ru"')
        self.assertContains(response, "Добро пожаловать")

    def test_english(self):
        response = self._get("en")
        self.assertContains(response, '<html lang="en"')
        self.assertContains(response, "Welcome")

    def test_auth_pages_have_preference_controls(self):
        response = self.client.get(reverse("register_email"))
        self.assertContains(response, "data-theme-toggle")
        self.assertContains(response, reverse("set_language"))


class ProfilePageTests(TestCase):
    def setUp(self):
        self.password = "Str0ng-Passw0rd!"
        self.user = User.objects.create_user(
            email="profile@example.com",
            password=self.password,
            first_name="Ali",
            last_name="Valiyev",
        )

    def test_profile_requires_login(self):
        response = self.client.get(reverse("profile"))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response["Location"].startswith(reverse("register_email")))

    def test_profile_renders_for_authenticated_user(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("profile"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ali Valiyev")
        self.assertContains(response, "profile@example.com")

    def test_update_profile_name(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("profile"),
            {"action": "update_profile", "first_name": "Vali", "last_name": "Karimov"},
        )
        self.assertRedirects(response, reverse("profile"))
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, "Vali")
        self.assertEqual(self.user.last_name, "Karimov")

    def test_change_password_success_and_wrong_current(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("profile"),
            {
                "action": "change_password",
                "current_password": "wrong",
                "new_password1": "N3w-Str0ng-Pass!",
                "new_password2": "N3w-Str0ng-Pass!",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(self.password))

        response = self.client.post(
            reverse("profile"),
            {
                "action": "change_password",
                "current_password": self.password,
                "new_password1": "N3w-Str0ng-Pass!",
                "new_password2": "N3w-Str0ng-Pass!",
            },
        )
        self.assertRedirects(response, reverse("profile"))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("N3w-Str0ng-Pass!"))
        self.assertIn("_auth_user_id", self.client.session)


class HttpEmailProviderTests(TestCase):
    @override_settings(BREVO_API_KEY="brevo-test-key", RESEND_API_KEY="", DEFAULT_FROM_EMAIL="MacroHub <no-reply@example.com>")
    def test_send_verification_code_uses_brevo_when_configured(self):
        with mock.patch("account.services.requests.post") as post_mock:
            post_mock.return_value.raise_for_status = mock.Mock()
            services.send_verification_code("student@example.com", "123456")
            post_mock.assert_called_once()
            self.assertIn("api.brevo.com", post_mock.call_args[0][0])

    @override_settings(BREVO_API_KEY="", RESEND_API_KEY="resend-test-key", DEFAULT_FROM_EMAIL="MacroHub <no-reply@example.com>")
    def test_send_verification_code_uses_resend_when_configured(self):
        with mock.patch("account.services.requests.post") as post_mock:
            post_mock.return_value.raise_for_status = mock.Mock()
            services.send_verification_code("student@example.com", "123456")
            post_mock.assert_called_once()
            self.assertIn("api.resend.com", post_mock.call_args[0][0])
