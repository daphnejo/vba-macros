import shutil
import tempfile
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.http import Http404
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse

from macrohub.views import serve_public_media

from . import services
from .helpers import youtube
from .models import (AmaliyMavzu, AmaliyModul, Mavzular, Modullar, TestModul, TestNatija, TestSavol,
                     Topshiriq, TopshiriqModul, YuborilganTopshiriq)

User = get_user_model()

MEDIA_TMP = tempfile.mkdtemp(prefix="macrohub-test-media-")


def tearDownModule():
    shutil.rmtree(MEDIA_TMP, ignore_errors=True)


class CatalogDataMixin:
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(email="student@example.com", password="Str0ng-Passw0rd!",
                                            first_name="S", last_name="T")
        cls.modul = Modullar.objects.create(title="Excel asoslari")
        cls.mavzu = Mavzular.objects.create(modul=cls.modul, title="Kirish", content="Matn",
                                            code_example="Sub Test()\n    MsgBox 1\nEnd Sub", order=1)
        cls.amodul = AmaliyModul.objects.create(name="Amaliy modul")
        cls.amavzu = AmaliyMavzu.objects.create(
            modul=cls.amodul, title="Jadval", task_description="Tavsif",
            step_by_step_guide="Birinchi qadam. Ikkinchi qadam.", code_example="MsgBox 1",
            explanation="Izoh", video_url="https://www.youtube.com/watch?v=dQw4w9WgXcQ", order=1,
        )
        cls.tmodul = TestModul.objects.create(name="Excel testi")
        cls.q1 = TestSavol.objects.create(modul=cls.tmodul, question="1?", option_a="a", option_b="b",
                                          option_c="c", option_d="d", correct_answer="A")
        cls.q2 = TestSavol.objects.create(modul=cls.tmodul, question="2?", option_a="a", option_b="b",
                                          option_c="c", option_d="d", correct_answer="B")
        cls.topmodul = TopshiriqModul.objects.create(name="Topshiriqlar")
        cls.topshiriq = Topshiriq.objects.create(modul=cls.topmodul, title="Ish haqi", description="Tavsif")


@override_settings(YOUTUBE_API_KEY="")
class PageRenderingTests(CatalogDataMixin, TestCase):
    def test_public_pages_render(self):
        urls = [
            reverse("home"), reverse("nazariy_qisim"), reverse("amaliy_qisim"), reverse("video_qism"),
            reverse("test_list"), reverse("mavzu_detail", args=[self.mavzu.pk]),
            reverse("amaliy_detail", args=[self.amavzu.pk]), reverse("video_detail", args=[self.amavzu.pk]),
        ]
        for url in urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "data-theme-toggle")
                self.assertContains(response, 'class="lang-menu"')

    def test_protected_pages_redirect_to_login(self):
        for url in (reverse("test_detail", args=[self.tmodul.pk]), reverse("topshiriq_list"),
                    reverse("topshiriq_detail", args=[self.topshiriq.pk])):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302)
            self.assertTrue(response["Location"].startswith(reverse("register_email")))

    def test_protected_pages_render_for_logged_in_user(self):
        self.client.force_login(self.user)
        for url in (reverse("test_detail", args=[self.tmodul.pk]), reverse("topshiriq_list"),
                    reverse("topshiriq_detail", args=[self.topshiriq.pk])):
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_missing_objects_return_404(self):
        for url in (reverse("mavzu_detail", args=[999]), reverse("amaliy_detail", args=[999]),
                    reverse("amaliy_mavzu_pdf", args=[999]), reverse("video_detail", args=[999])):
            self.assertEqual(self.client.get(url).status_code, 404, url)

    def test_practical_lesson_shows_video_player(self):
        response = self.client.get(reverse("amaliy_detail", args=[self.amavzu.pk]))
        self.assertContains(response, 'data-embed-url="https://www.youtube.com/embed/dQw4w9WgXcQ"')

    def test_theme_script_is_loaded_before_stylesheets(self):
        html = self.client.get(reverse("home")).content.decode()
        self.assertLess(html.index("js/theme.js"), html.index("css/base/theme.css"))

    def test_home_shows_dashboard_stats_and_profile_progress(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Module1.bas")
        self.assertContains(response, self.mavzu.title)
        self.assertContains(response, self.amavzu.title)

        self.client.force_login(self.user)
        response = self.client.get(reverse("home"))
        self.assertContains(response, reverse("profile"))

    def test_pdf_generation(self):
        response = self.client.get(reverse("amaliy_mavzu_pdf", args=[self.amavzu.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertTrue(response.content.startswith(b"%PDF"))
        self.assertIn("attachment", response["Content-Disposition"])


@override_settings(YOUTUBE_API_KEY="")
class LanguageSwitchingTests(CatalogDataMixin, TestCase):
    def test_set_language_preserves_page_and_persists(self):
        next_url = reverse("nazariy_qisim")
        response = self.client.post(reverse("set_language"), {"language": "ru", "next": next_url})
        self.assertRedirects(response, next_url)
        self.assertEqual(response.cookies[settings.LANGUAGE_COOKIE_NAME].value, "ru")

        page = self.client.get(next_url)
        self.assertContains(page, '<html lang="ru"')
        self.assertContains(page, "Теоретические материалы")
        self.assertContains(page, 'aria-current="true"')

        # A later request (refresh / navigation) keeps the language.
        self.assertContains(self.client.get(reverse("video_qism")), "Видеоуроки по макросам")

    def test_all_languages_translate_main_pages(self):
        expected = {
            "uz": ("Bosh sahifa", "Nazariy Ma’lumotlar"),
            "ru": ("Главная", "Теоретические материалы"),
            "en": ("Home", "Theoretical materials"),
        }
        for lang, (nav, title) in expected.items():
            with self.subTest(lang=lang):
                self.client.post(reverse("set_language"), {"language": lang, "next": "/"})
                response = self.client.get(reverse("nazariy_qisim"))
                self.assertContains(response, f'<html lang="{lang}"')
                self.assertContains(response, nav)
                self.assertContains(response, title)

    def test_language_switch_works_for_authenticated_user(self):
        self.client.force_login(self.user)
        self.client.post(reverse("set_language"), {"language": "en", "next": reverse("topshiriq_list")})
        self.assertContains(self.client.get(reverse("topshiriq_list")), "Assignments")

    def test_unsafe_next_url_is_ignored(self):
        response = self.client.post(reverse("set_language"), {"language": "en", "next": "https://evil.example/"})
        self.assertNotIn("evil.example", response.get("Location", ""))


@override_settings(YOUTUBE_API_KEY="")
class TestScoringTests(CatalogDataMixin, TestCase):
    def test_scoring_and_result_saved(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("test_detail", args=[self.tmodul.pk]),
                                    {f"savol_{self.q1.pk}": "A", f"savol_{self.q2.pk}": "C"})
        self.assertEqual(response.status_code, 200)
        result = TestNatija.objects.get(user=self.user)
        self.assertEqual((result.correct_answers, result.wrong_answers, result.score_percent), (1, 1, 50))
        self.assertEqual(result.grade, "Qoniqarsiz")  # stored value unchanged (Uzbek)
        self.assertContains(response, "Qoniqarsiz")   # default language uz

    def test_grade_label_is_translated(self):
        self.client.force_login(self.user)
        self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = "en"
        response = self.client.post(reverse("test_detail", args=[self.tmodul.pk]),
                                    {f"savol_{self.q1.pk}": "A", f"savol_{self.q2.pk}": "B"})
        self.assertContains(response, "Excellent")
        self.assertEqual(TestNatija.objects.get().grade, "A'lo")

    def test_empty_test_does_not_crash(self):
        empty = TestModul.objects.create(name="Bo'sh")
        self.client.force_login(self.user)
        response = self.client.post(reverse("test_detail", args=[empty.pk]), {})
        self.assertRedirects(response, reverse("test_list"))
        self.assertFalse(TestNatija.objects.exists())

    def test_grade_boundaries(self):
        self.assertEqual(services.grade_for(90), "A'lo")
        self.assertEqual(services.grade_for(75), "Yaxshi")
        self.assertEqual(services.grade_for(60), "Qoniqarli")
        self.assertEqual(services.grade_for(59), "Qoniqarsiz")


@override_settings(MEDIA_ROOT=MEDIA_TMP, YOUTUBE_API_KEY="")
class AssignmentSubmissionTests(CatalogDataMixin, TestCase):
    def _upload(self, name="yechim.xlsm", content=b"data"):
        return SimpleUploadedFile(name, content)

    def test_submit_and_block_resubmission(self):
        self.client.force_login(self.user)
        url = reverse("topshiriq_detail", args=[self.topshiriq.pk])
        response = self.client.post(url, {"solution_file": self._upload(), "comment": "ok"})
        self.assertRedirects(response, url)
        submission = YuborilganTopshiriq.objects.get()
        self.assertEqual(submission.status, "pending")

        # A pending submission cannot be replaced.
        self.client.post(url, {"solution_file": self._upload("b.xlsx")})
        self.assertEqual(YuborilganTopshiriq.objects.count(), 1)

        # After rejection the user can submit again (same record, back to pending).
        submission.status = "rejected"
        submission.save()
        self.client.post(url, {"solution_file": self._upload("c.xlsx")})
        submission.refresh_from_db()
        self.assertEqual(submission.status, "pending")
        self.assertTrue(submission.solution_file.name.endswith(".xlsx"))

    def test_disallowed_extension_and_missing_file(self):
        self.client.force_login(self.user)
        url = reverse("topshiriq_detail", args=[self.topshiriq.pk])
        self.assertEqual(self.client.post(url, {"solution_file": self._upload("x.html")}).status_code, 200)
        self.assertEqual(self.client.post(url, {}).status_code, 200)
        self.assertFalse(YuborilganTopshiriq.objects.exists())

    def test_submission_file_access_control(self):
        submission = YuborilganTopshiriq.objects.create(
            user=self.user, topshiriq=self.topshiriq, solution_file=self._upload())
        url = reverse("submission_file", args=[submission.pk])

        other = User.objects.create_user(email="other@example.com", password="x-Passw0rd-1")
        self.client.force_login(other)
        self.assertEqual(self.client.get(url).status_code, 404)

        self.client.force_login(self.user)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(b"".join(response.streaming_content), b"data")

        staff = User.objects.create_user(email="staff@example.com", password="x-Passw0rd-1", is_staff=True)
        self.client.force_login(staff)
        self.assertEqual(self.client.get(url).status_code, 200)

    @override_settings(PRIVATE_MEDIA_PREFIXES=("yechimlar/",))
    def test_private_media_is_not_served_publicly(self):
        request = RequestFactory().get("/media/x")
        for path in ("yechimlar/a.pdf", "foo/../yechimlar/a.pdf", "./yechimlar/a.pdf", "yechimlar"):
            with self.subTest(path=path), self.assertRaises(Http404):
                serve_public_media(request, path)


class AdminSmokeTests(CatalogDataMixin, TestCase):
    def test_admin_changelists_render(self):
        admin_user = User.objects.create_superuser(email="admin@example.com", password="Adm1n-Passw0rd!")
        self.client.force_login(admin_user)
        for model in ("macros/mavzular", "macros/amaliymavzu", "macros/testnatija",
                      "macros/yuborilgantopshiriq", "account/customuser"):
            with self.subTest(model=model):
                self.assertEqual(self.client.get(f"/admin/{model}/").status_code, 200)


class YoutubeHelperTests(TestCase):
    def test_extract_and_embed(self):
        for url in ("https://www.youtube.com/watch?v=dQw4w9WgXcQ", "https://youtu.be/dQw4w9WgXcQ",
                    "https://www.youtube.com/shorts/dQw4w9WgXcQ"):
            self.assertEqual(youtube.embed_url(url), "https://www.youtube.com/embed/dQw4w9WgXcQ")
        self.assertEqual(youtube.embed_url(None), "")

    def test_parse_duration(self):
        self.assertEqual(youtube.format_duration(youtube.parse_iso8601_duration("PT1H2M3S")), "1:02:03")
        self.assertEqual(youtube.format_duration(youtube.parse_iso8601_duration("PT4M5S")), "4:05")
        self.assertIsNone(youtube.parse_iso8601_duration("bad"))

    @override_settings(YOUTUBE_API_KEY="")
    def test_no_api_key_means_no_network_call(self):
        with mock.patch.object(youtube.requests, "get") as get:
            self.assertIsNone(youtube.get_video_duration("https://youtu.be/dQw4w9WgXcQ"))
            get.assert_not_called()

    @override_settings(YOUTUBE_API_KEY="test-key")
    def test_api_errors_are_handled(self):
        from django.core.cache import cache
        cache.clear()
        with mock.patch.object(youtube.requests, "get", side_effect=youtube.requests.ConnectionError):
            self.assertIsNone(youtube.get_video_duration("https://youtu.be/dQw4w9WgXcQ"))

    @override_settings(YOUTUBE_API_KEY="test-key")
    def test_api_success_is_cached(self):
        from django.core.cache import cache
        cache.clear()
        fake = mock.Mock()
        fake.json.return_value = {"items": [{"contentDetails": {"duration": "PT3M33S"}}]}
        fake.raise_for_status.return_value = None
        with mock.patch.object(youtube.requests, "get", return_value=fake) as get:
            self.assertEqual(youtube.get_video_duration("https://youtu.be/dQw4w9WgXcQ"), "3:33")
            self.assertEqual(youtube.get_video_duration("https://youtu.be/dQw4w9WgXcQ"), "3:33")
            self.assertEqual(get.call_count, 1)
