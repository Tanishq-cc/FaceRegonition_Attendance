import re
import sys
import tempfile
from datetime import datetime, timezone
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import Mock, patch

import mongomock
import numpy as np
from django.core import mail
from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from pymongo.errors import ServerSelectionTimeoutError
from PIL import Image
from rest_framework.test import APISimpleTestCase

from attendance.models import (
    attendance_exists_for_date,
    create_attendance,
    get_face_encoding,
    save_face_encoding,
)
from mongodb import close_database, configure_database_for_tests, get_database
from students.models import (
    admin_exists,
    create_admin,
    create_student,
    find_student_by_username,
    student_password_matches,
)
from students.face_images import delete_face_image, save_face_image
from students.password_validation import validate_account_password


class MongoApiTestCase(APISimpleTestCase):
    def setUp(self):
        super().setUp()
        self.mongo_client = mongomock.MongoClient(tz_aware=True)
        configure_database_for_tests(self.mongo_client["face_attendance_test"])
        self.addCleanup(self.mongo_client.close)
        self.addCleanup(close_database)
        self.email_settings = override_settings(
            EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
            DEFAULT_FROM_EMAIL="attendance@example.com",
        )
        self.email_settings.enable()
        self.addCleanup(self.email_settings.disable)
        mail.outbox.clear()

    def make_face_image(self):
        image_bytes = BytesIO()
        Image.new("RGB", (10, 10), color="white").save(image_bytes, format="PNG")
        return SimpleUploadedFile(
            "face.png",
            image_bytes.getvalue(),
            content_type="image/png",
        )

    def request_signup_code(self, endpoint, email):
        response = self.client.post(endpoint, {"email": email}, format="json")
        self.assertEqual(response.status_code, 200)
        return re.search(r"\b\d{6}\b", mail.outbox[-1].body).group()


class HealthCheckTests(MongoApiTestCase):
    @override_settings(
        SECURE_SSL_REDIRECT=True,
        SECURE_PROXY_SSL_HEADER=("HTTP_X_FORWARDED_PROTO", "https"),
    )
    @patch("attendance_system.urls.ping_database")
    def test_health_endpoint_returns_ok_when_mongodb_is_reachable(self, ping):
        response = self.client.get(
            "/health/",
            HTTP_X_FORWARDED_PROTO="https",
        )
        root_response = self.client.get(
            "/",
            HTTP_X_FORWARDED_PROTO="https",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})
        self.assertEqual(root_response.status_code, 200)
        self.assertEqual(root_response.json(), {"status": "ok"})
        self.assertEqual(ping.call_count, 2)

    @patch(
        "attendance_system.urls.ping_database",
        side_effect=ServerSelectionTimeoutError("private connection details"),
    )
    def test_health_endpoint_logs_mongodb_error_without_exposing_details(self, ping):
        with self.assertLogs("attendance_system.urls", level="ERROR") as logs:
            response = self.client.get("/health/")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {"status": "unavailable"})
        self.assertIn("ServerSelectionTimeoutError", logs.output[0])
        self.assertNotIn("private connection details", logs.output[0])

    @override_settings(MONGODB_URI="", IS_VERCEL=True)
    @patch(
        "attendance_system.urls.ping_database",
        side_effect=ImproperlyConfigured("MONGODB_URI must be configured."),
    )
    def test_health_endpoint_reports_missing_vercel_uri_as_unavailable(self, ping):
        with self.assertLogs("attendance_system.urls", level="ERROR") as logs:
            response = self.client.get("/health/")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {"status": "unavailable"})
        self.assertIn("ImproperlyConfigured", logs.output[0])


class VercelFaceImageStorageTests(MongoApiTestCase):
    @override_settings(
        CLOUDINARY_URL="cloudinary://test:test@face-attendance",
        IS_VERCEL=True,
    )
    @patch(
        "cloudinary.uploader.upload",
        return_value={"public_id": "face-attendance/student-face"},
    )
    def test_face_photos_are_persisted_as_authenticated_cloudinary_assets(
        self,
        upload,
    ):
        image_reference, encoding = save_face_image(
            self.make_face_image(),
            lambda image_path: SimpleNamespace(
                tobytes=lambda: b"encoded-face"
            ),
        )

        self.assertEqual(
            image_reference,
            "cloudinary://face-attendance/student-face",
        )
        self.assertEqual(encoding, b"encoded-face")
        self.assertEqual(upload.call_args.kwargs["type"], "authenticated")

    @override_settings(IS_VERCEL=True, CLOUDINARY_URL="")
    def test_vercel_face_upload_requires_persistent_storage_configuration(self):
        with self.assertRaisesMessage(ImproperlyConfigured, "CLOUDINARY_URL"):
            save_face_image(self.make_face_image(), lambda image_path: None)

    @override_settings(
        CLOUDINARY_URL="cloudinary://test:test@face-attendance",
        IS_VERCEL=True,
    )
    @patch("cloudinary.uploader.destroy", return_value={"result": "ok"})
    def test_deleting_face_photo_removes_cloudinary_asset(self, destroy):
        delete_face_image("cloudinary://face-attendance/student-face")

        destroy.assert_called_once_with(
            "face-attendance/student-face",
            invalidate=True,
            resource_type="image",
            type="authenticated",
        )


class StudentRegistrationTests(MongoApiTestCase):
    def setUp(self):
        super().setUp()
        self.media_dir = tempfile.TemporaryDirectory()
        self.media_settings = override_settings(MEDIA_ROOT=self.media_dir.name)
        self.media_settings.enable()
        self.addCleanup(self.media_dir.cleanup)
        self.addCleanup(self.media_settings.disable)

    @patch("students.views.generate_face_encoding")
    def test_registration_creates_student_and_face_encoding(self, generate_encoding):
        generate_encoding.return_value = SimpleNamespace(
            tobytes=lambda: np.zeros(128, dtype=np.float64).tobytes()
        )
        code = self.request_signup_code(
            reverse("student_send_verification_code"),
            "newstudent@example.com",
        )
        response = self.client.post(
            reverse("student_register"),
            {
                "name": "New Student",
                "username": "newstudent",
                "email": "newstudent@example.com",
                "password": "securepass123",
                "verification_code": code,
                "face_image": self.make_face_image(),
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, 201)
        student = find_student_by_username("newstudent")
        self.assertTrue(student["is_active"])
        self.assertTrue(student_password_matches(student, "securepass123"))
        self.assertIsNotNone(get_face_encoding(student["_id"]))

    def test_registration_requires_face_photo(self):
        code = self.request_signup_code(
            reverse("student_send_verification_code"),
            "newstudent@example.com",
        )
        response = self.client.post(
            reverse("student_register"),
            {
                "name": "New Student",
                "username": "newstudent",
                "email": "newstudent@example.com",
                "password": "securepass123",
                "verification_code": code,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIsNone(find_student_by_username("newstudent"))

    @patch("students.views.generate_face_encoding", return_value=None)
    def test_registration_rejects_photo_without_one_face(self, generate_encoding):
        code = self.request_signup_code(
            reverse("student_send_verification_code"),
            "newstudent@example.com",
        )
        response = self.client.post(
            reverse("student_register"),
            {
                "name": "New Student",
                "username": "newstudent",
                "email": "newstudent@example.com",
                "password": "securepass123",
                "verification_code": code,
                "face_image": self.make_face_image(),
            },
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIsNone(find_student_by_username("newstudent"))

    def test_registration_rejects_invalid_verification_code(self):
        self.request_signup_code(
            reverse("student_send_verification_code"),
            "newstudent@example.com",
        )
        response = self.client.post(
            reverse("student_register"),
            {
                "name": "New Student",
                "username": "newstudent",
                "email": "newstudent@example.com",
                "password": "securepass123",
                "verification_code": "000000",
                "face_image": self.make_face_image(),
            },
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIsNone(find_student_by_username("newstudent"))


class AdminAuthenticationTests(MongoApiTestCase):
    def test_password_similarity_validation_uses_account_field_labels(self):
        with self.assertRaises(ValidationError) as raised:
            validate_account_password(
                "office-manager123!",
                "office-manager",
                "Office Manager",
                "office@example.com",
            )

        self.assertIn("too similar", " ".join(raised.exception.messages).lower())

    def test_admin_can_log_in_using_email_address(self):
        create_admin(
            "office-manager",
            "Office Manager",
            "office@example.com",
            "Blue!Willow_7419",
        )
        response = self.client.post(
            reverse("admin_login"),
            {
                "username": "office@example.com",
                "password": "Blue!Willow_7419",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["username"], "office-manager")

    def test_admin_login_returns_token_that_authorizes_protected_api(self):
        create_admin(
            "office-manager",
            "Office Manager",
            "office@example.com",
            "Blue!Willow_7419",
        )
        response = self.client.post(
            reverse("admin_login"),
            {
                "username": "office-manager",
                "password": "Blue!Willow_7419",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["is_staff"])
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {response.data['access']}"
        )
        dashboard = self.client.get(reverse("admin_dashboard_statistics"))
        self.assertEqual(dashboard.status_code, 200)

    def test_admin_endpoints_reject_anonymous_requests(self):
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

    def test_registration_requires_valid_email_code(self):
        code = self.request_signup_code(
            reverse("admin_send_verification_code"),
            "office@example.com",
        )
        response = self.client.post(
            reverse("admin_register"),
            {
                "name": "Office Manager",
                "username": "office-manager",
                "email": "office@example.com",
                "password": "Blue!Willow_7419",
                "verification_code": code,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertTrue(admin_exists(username="office-manager"))


class AttendanceStorageTests(MongoApiTestCase):
    def test_attendance_is_unique_per_student_per_day(self):
        student = create_student(
            "newstudent",
            "securepass123",
            "New Student",
            "student@example.com",
        )
        create_attendance(student["_id"], "Present", 98.5)
        self.assertTrue(
            attendance_exists_for_date(
                student["_id"],
                timezone_now_date(),
            )
        )

    def test_face_attendance_records_a_match_and_blocks_duplicate(
        self,
    ):
        student = create_student(
            "newstudent",
            "securepass123",
            "New Student",
            "student@example.com",
        )
        save_face_encoding(
            student["_id"],
            np.zeros(128, dtype=np.float64).tobytes(),
        )
        fake_cv2 = SimpleNamespace(
            imdecode=Mock(return_value=np.zeros((10, 10, 3), dtype=np.uint8)),
            IMREAD_COLOR=1,
            cvtColor=Mock(return_value=np.zeros((10, 10, 3), dtype=np.uint8)),
            COLOR_BGR2RGB=2,
        )
        fake_face_recognition = SimpleNamespace(
            face_locations=Mock(return_value=[(0, 10, 10, 0)]),
            face_encodings=Mock(
                return_value=[np.zeros(128, dtype=np.float64)]
            ),
            face_distance=Mock(return_value=np.array([0.1])),
        )
        with patch.dict(
            sys.modules,
            {"cv2": fake_cv2, "face_recognition": fake_face_recognition},
        ):
            response = self.client.post(
                reverse("mark_attendance"),
                {"student_id": student["_id"], "image": "aGVsbG8="},
                format="json",
            )
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.data["status"], "Present")

            duplicate = self.client.post(
                reverse("mark_attendance"),
                {"student_id": student["_id"], "image": "aGVsbG8="},
                format="json",
            )
        self.assertEqual(duplicate.status_code, 400)
        self.assertEqual(duplicate.data["status"], "Already marked")

    def test_admin_report_and_student_summary_use_mongo_documents(self):
        create_admin(
            "office-manager",
            "Office Manager",
            "office@example.com",
            "Blue!Willow_7419",
        )
        student = create_student(
            "newstudent",
            "securepass123",
            "New Student",
            "student@example.com",
        )
        create_attendance(
            student["_id"],
            "Present",
            97.5,
            now=datetime(2026, 12, 19, 9, 0, tzinfo=timezone.utc),
        )
        create_attendance(
            student["_id"],
            "Absent",
            0.0,
            now=datetime(2026, 12, 20, 9, 0, tzinfo=timezone.utc),
        )
        login = self.client.post(
            reverse("admin_login"),
            {
                "username": "office-manager",
                "password": "Blue!Willow_7419",
            },
            format="json",
        )
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {login.data['access']}"
        )

        report = self.client.get(
            reverse(
                "attendance_report_for_student",
                kwargs={"student_id": student["_id"]},
            ),
            {"start_date": "2026-12-19", "end_date": "2026-12-20"},
        )
        student_list = self.client.get(reverse("admin_get_all_students"))

        self.assertEqual(report.status_code, 200)
        self.assertEqual(report.data["count"], 2)
        self.assertEqual(report.data["data"][0]["student"]["id"], student["_id"])
        self.assertEqual(student_list.status_code, 200)
        self.assertEqual(
            student_list.data["students"][0]["attendance_summary"],
            {
                "total_records": 2,
                "present": 1,
                "absent": 1,
                "percentage": 50.0,
            },
        )


class PasswordResetTests(MongoApiTestCase):
    def setUp(self):
        super().setUp()
        self.debug_settings = override_settings(DEBUG=False)
        self.debug_settings.enable()
        self.addCleanup(self.debug_settings.disable)

    def test_admin_reset_code_is_emailed_and_not_returned(self):
        create_admin(
            "office-manager",
            "Office Manager",
            "office@example.com",
            "OriginalPassword_123",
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

    def test_student_reset_code_is_emailed_and_changes_the_password(self):
        student = create_student(
            "newstudent",
            "OriginalPassword_123",
            "New Student",
            "student@example.com",
        )
        response = self.client.post(
            reverse("student_forgot_password"),
            {"username": student["username"]},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("reset_code", response.data)
        self.assertEqual(mail.outbox[-1].to, ["student@example.com"])
        reset_code = re.search(r"\b\d{6}\b", mail.outbox[-1].body).group()

        reset = self.client.post(
            reverse("student_reset_password"),
            {
                "username": student["username"],
                "reset_code": reset_code,
                "new_password": "ReplacementPassword_123",
            },
            format="json",
        )
        self.assertEqual(reset.status_code, 200)
        updated_student = find_student_by_username("newstudent")
        self.assertTrue(
            student_password_matches(
                updated_student,
                "ReplacementPassword_123",
            )
        )


def timezone_now_date():
    from django.utils import timezone

    return timezone.localdate().isoformat()
