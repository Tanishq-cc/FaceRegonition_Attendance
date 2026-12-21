from io import BytesIO
import re
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core import mail
from django.core.cache import cache
from django.test import SimpleTestCase, override_settings
from django.urls import reverse
from django.contrib.auth.models import User
from PIL import Image
from rest_framework.test import APITestCase

from attendance.models import FaceEncoding
from students.models import Student


class HealthCheckTests(SimpleTestCase):
    @override_settings(
        SECURE_SSL_REDIRECT=True,
        SECURE_PROXY_SSL_HEADER=("HTTP_X_FORWARDED_PROTO", "https"),
    )
    def test_health_endpoint_returns_ok(self):
        response = self.client.get(
            "/health/",
            HTTP_X_FORWARDED_PROTO="https",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})


class StudentRegistrationTests(APITestCase):
    def setUp(self):
        self.email_settings = override_settings(
            EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
            DEFAULT_FROM_EMAIL="attendance@example.com",
        )
        self.email_settings.enable()
        self.addCleanup(self.email_settings.disable)
        cache.clear()
        mail.outbox.clear()
        self.addCleanup(cache.clear)
        self.media_dir = tempfile.TemporaryDirectory()
        self.media_settings = override_settings(MEDIA_ROOT=self.media_dir.name)
        self.media_settings.enable()
        self.addCleanup(self.media_dir.cleanup)
        self.addCleanup(self.media_settings.disable)
        self.url = reverse("student_register")

    def make_face_image(self):
        image_bytes = BytesIO()
        Image.new("RGB", (10, 10), color="white").save(image_bytes, format="PNG")
        return SimpleUploadedFile(
            "face.png",
            image_bytes.getvalue(),
            content_type="image/png",
        )

    def registration_data(self):
        code_response = self.client.post(
            reverse("student_send_verification_code"),
            {"email": "newstudent@example.com"},
            format="json",
        )
        self.assertEqual(code_response.status_code, 200)
        code = re.search(r"\b\d{6}\b", mail.outbox[-1].body).group()
        return {
            "name": "New Student",
            "username": "newstudent",
            "email": "newstudent@example.com",
            "password": "securepass123",
            "verification_code": code,
            "face_image": self.make_face_image(),
        }

    @patch("students.views.generate_face_encoding")
    def test_registration_creates_active_student_and_face_encoding(self, generate_encoding):
        generate_encoding.return_value = SimpleNamespace(tobytes=lambda: b"face-encoding")

        response = self.client.post(self.url, self.registration_data(), format="multipart")

        self.assertEqual(response.status_code, 201)
        student = Student.objects.get(username="newstudent")
        self.assertTrue(student.is_active)
        self.assertTrue(student.check_password("securepass123"))
        self.assertTrue(FaceEncoding.objects.filter(student=student).exists())

    def test_registration_requires_face_photo(self):
        data = self.registration_data()
        data.pop("face_image")

        response = self.client.post(self.url, data, format="multipart")

        self.assertEqual(response.status_code, 400)
        self.assertFalse(Student.objects.exists())

    def test_registration_rejects_invalid_email_verification_code(self):
        data = self.registration_data()
        data["verification_code"] = "000000" if data["verification_code"] != "000000" else "000001"

        response = self.client.post(self.url, data, format="multipart")

        self.assertEqual(response.status_code, 400)
        self.assertIn("verification code", response.data["error"])
        self.assertFalse(Student.objects.exists())

    @patch("students.views.generate_face_encoding", return_value=None)
    def test_registration_rejects_photo_without_exactly_one_face(self, generate_encoding):
        response = self.client.post(self.url, self.registration_data(), format="multipart")

        self.assertEqual(response.status_code, 400)
        self.assertFalse(Student.objects.exists())

    def test_registration_rejects_case_insensitive_duplicate_username(self):
        Student.objects.create(
            username="newstudent",
            password="securepass123",
            name="Existing Student",
            email="existing@example.com",
        )
        data = self.registration_data()
        data["username"] = "NewStudent"

        response = self.client.post(self.url, data, format="multipart")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Student.objects.count(), 1)

    def test_admin_student_creation_requires_staff_login(self):
        response = self.client.post(
            reverse("admin_create_student"),
            {},
            format="multipart",
        )

        self.assertIn(response.status_code, (401, 403))


class AdminRegistrationTests(APITestCase):
    def setUp(self):
        self.email_settings = override_settings(
            EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
            DEFAULT_FROM_EMAIL="attendance@example.com",
        )
        self.email_settings.enable()
        self.addCleanup(self.email_settings.disable)
        cache.clear()
        mail.outbox.clear()
        self.addCleanup(cache.clear)
        self.url = reverse("admin_register")

    def registration_data(self):
        code_response = self.client.post(
            reverse("admin_send_verification_code"),
            {"email": "office@example.com"},
            format="json",
        )
        self.assertEqual(code_response.status_code, 200)
        code = re.search(r"\b\d{6}\b", mail.outbox[-1].body).group()
        return {
            "name": "Office Manager",
            "username": "office-manager",
            "email": "office@example.com",
            "password": "Blue!Willow_7419",
            "verification_code": code,
        }

    def test_registration_creates_staff_account_but_not_superuser(self):
        data = self.registration_data()
        response = self.client.post(self.url, data, format="json")

        self.assertEqual(response.status_code, 201)
        user = User.objects.get(username="office-manager")
        self.assertTrue(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertTrue(user.check_password(data["password"]))

    def test_registration_rejects_invalid_email_verification_code(self):
        data = self.registration_data()
        data["verification_code"] = "000000" if data["verification_code"] != "000000" else "000001"

        response = self.client.post(self.url, data, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("verification code", response.data["error"])
        self.assertFalse(User.objects.exists())

    def test_staff_account_can_log_in_as_admin(self):
        data = self.registration_data()
        User.objects.create_user(
            username="office-manager",
            email="office@example.com",
            password=data["password"],
            is_staff=True,
        )

        response = self.client.post(
            reverse("admin_login"),
            {
                "username": "office-manager",
                "password": data["password"],
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["is_staff"])
        self.assertFalse(response.data["is_superuser"])
        self.assertIn("sessionid", response.cookies)

        dashboard_response = self.client.get(reverse("admin_attendance_dashboard"))
        self.assertEqual(dashboard_response.status_code, 200)

    def test_admin_login_access_token_authorizes_requests_without_session_cookie(self):
        User.objects.create_user(
            username="office-manager",
            password="Blue!Willow_7419",
            is_staff=True,
        )

        login_response = self.client.post(
            reverse("admin_login"),
            {
                "username": "office-manager",
                "password": "Blue!Willow_7419",
            },
            format="json",
        )

        self.assertEqual(login_response.status_code, 200)
        access_token = login_response.data["access"]
        self.client.cookies.pop("sessionid", None)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token}")

        dashboard_response = self.client.get(reverse("admin_dashboard_statistics"))

        self.assertEqual(dashboard_response.status_code, 200)

    def test_staff_account_can_access_admin_dashboard(self):
        user = User.objects.create_user(
            username="office-manager",
            password="Blue!Willow_7419",
            is_staff=True,
        )
        self.client.force_authenticate(user=user)

        response = self.client.get(reverse("admin_attendance_dashboard"))

        self.assertEqual(response.status_code, 200)

    def test_admin_data_endpoints_reject_anonymous_requests(self):
        for endpoint in (
            "admin_get_all_students",
            "admin_dashboard_statistics",
            "admin_attendance_dashboard",
            "attendance_report",
            "attendance_analytics",
        ):
            with self.subTest(endpoint=endpoint):
                response = self.client.get(reverse(endpoint))
                self.assertIn(response.status_code, (401, 403))


class PasswordResetTests(APITestCase):
    def setUp(self):
        self.email_settings = override_settings(
            DEBUG=False,
            EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
            DEFAULT_FROM_EMAIL="attendance@example.com",
        )
        self.email_settings.enable()
        self.addCleanup(self.email_settings.disable)
        cache.clear()
        mail.outbox.clear()
        self.addCleanup(cache.clear)

    def test_admin_reset_code_is_emailed_and_not_returned_in_production(self):
        User.objects.create_user(
            username="office-manager",
            email="office@example.com",
            password="OriginalPassword_123",
            is_staff=True,
        )

        response = self.client.post(
            reverse("admin_forgot_password"),
            {"username": "office-manager"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("reset_code", response.data)
        self.assertEqual(mail.outbox[-1].to, ["office@example.com"])
        self.assertRegex(mail.outbox[-1].body, r"\b\d{6}\b")

    def test_student_reset_code_is_emailed_and_not_returned_in_production(self):
        Student.objects.create(
            username="newstudent",
            password="OriginalPassword_123",
            name="New Student",
            email="student@example.com",
        )

        response = self.client.post(
            reverse("student_forgot_password"),
            {"username": "newstudent"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("reset_code", response.data)
        self.assertEqual(mail.outbox[-1].to, ["student@example.com"])
        self.assertRegex(mail.outbox[-1].body, r"\b\d{6}\b")

    def test_student_reset_uses_emailed_code_and_hashes_new_password(self):
        student = Student.objects.create(
            username="newstudent",
            password="OriginalPassword_123",
            name="New Student",
            email="student@example.com",
        )
        self.client.post(
            reverse("student_forgot_password"),
            {"username": student.username},
            format="json",
        )
        reset_code = re.search(r"\b\d{6}\b", mail.outbox[-1].body).group()

        response = self.client.post(
            reverse("student_reset_password"),
            {
                "username": student.username,
                "reset_code": reset_code,
                "new_password": "ReplacementPassword_123",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        student.refresh_from_db()
        self.assertTrue(student.check_password("ReplacementPassword_123"))
