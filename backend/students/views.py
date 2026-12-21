import hashlib
import logging
import secrets
from datetime import timedelta
from smtplib import SMTPException

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.core.exceptions import (
    ImproperlyConfigured,
    ValidationError as DjangoValidationError,
)
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.utils import timezone
from pymongo.errors import DuplicateKeyError
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.response import Response

from attendance.models import attendance_records, save_face_encoding
from mongodb import get_database
from .authentication import create_access_token
from .models import (
    AccountAlreadyExists,
    admin_exists,
    admin_password_matches,
    check_verification_code,
    create_admin,
    create_student,
    delete_student,
    delete_verification_code,
    find_admin_by_login,
    find_admin_by_username,
    find_student_by_id,
    find_student_by_username,
    list_students,
    save_verification_code,
    student_exists,
    student_password_matches,
    update_admin_password,
    update_student_last_login,
    update_student_password,
)
from .password_validation import validate_account_password
from .face_images import delete_face_image, save_face_image
from .serializers import StudentCreateSerializer


logger = logging.getLogger(__name__)
SIGNUP_CODE_TTL = 600
SIGNUP_CODE_COOLDOWN = 60
SIGNUP_CODE_MAX_ATTEMPTS = 5


def generate_face_encoding(image_path):
    from ai.face_service import generate_face_encoding as encode_face

    return encode_face(image_path)


def _signup_email_hash(email):
    return hashlib.sha256(email.encode("utf-8")).hexdigest()


def _code_key(purpose, account_type, identifier):
    return f"{purpose}:{account_type}:{identifier}"


def _send_signup_verification_code(request, account_type):
    email = str(request.data.get("email") or "").strip().lower()
    try:
        validate_email(email)
    except DjangoValidationError:
        return Response(
            {"error": "Enter a valid email address"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if settings.EMAIL_BACKEND.endswith("smtp.EmailBackend") and not all(
        (
            settings.EMAIL_HOST,
            settings.EMAIL_HOST_USER,
            settings.EMAIL_HOST_PASSWORD,
        )
    ):
        return Response(
            {"error": "Email delivery is not configured on the server"},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    now = timezone.now()
    key = _code_key("signup", account_type, _signup_email_hash(email))
    existing = get_database().verification_codes.find_one({"_id": key})
    if existing and existing["created_at"] > now - timedelta(
        seconds=SIGNUP_CODE_COOLDOWN
    ):
        return Response(
            {"error": "Please wait a minute before requesting another code"},
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )

    code = f"{secrets.randbelow(1_000_000):06d}"
    save_verification_code(
        key,
        account_type,
        make_password(code),
        now,
        now + timedelta(seconds=SIGNUP_CODE_TTL),
    )

    try:
        sent = send_mail(
            subject="Your attendance system verification code",
            message=f"Your verification code is {code}. It expires in 10 minutes.",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            fail_silently=False,
        )
    except (OSError, SMTPException):
        logger.exception("Could not send %s signup verification email", account_type)
        delete_verification_code(key)
        return Response(
            {"error": "Could not send the verification email. Please try again later."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    if sent != 1:
        delete_verification_code(key)
        return Response(
            {"error": "Could not send the verification email. Please try again later."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    return Response(
        {"message": "If this email can be registered, a verification code has been sent."},
        status=status.HTTP_200_OK,
    )


def _signup_code_is_valid(account_type, email, supplied_code):
    if (
        not isinstance(supplied_code, str)
        or len(supplied_code) != 6
        or not supplied_code.isdigit()
    ):
        return False
    key = _code_key("signup", account_type, _signup_email_hash(email))
    return check_verification_code(
        key,
        supplied_code,
        timezone.now(),
        max_attempts=SIGNUP_CODE_MAX_ATTEMPTS,
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def send_student_verification_code(request):
    return _send_signup_verification_code(request, "student")


@api_view(["POST"])
@permission_classes([AllowAny])
def send_admin_verification_code(request):
    return _send_signup_verification_code(request, "admin")


@api_view(["POST"])
@permission_classes([AllowAny])
def admin_login(request):
    username = str(request.data.get("username") or "").strip()
    password = request.data.get("password")
    if not username or not isinstance(password, str) or not password:
        return Response(
            {"error": "Username/email and password required"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    admin = find_admin_by_login(username)
    if not admin_password_matches(admin, password):
        return Response(
            {"error": "Invalid credentials"},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    return Response(
        {
            "id": admin["_id"],
            "username": admin["username"],
            "email": admin.get("email", ""),
            "is_staff": admin.get("is_staff", False),
            "is_superuser": admin.get("is_superuser", False),
            "access": create_access_token(admin),
        },
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def admin_register(request):
    username = str(request.data.get("username") or "").strip()
    name = str(request.data.get("name") or "").strip()
    email = str(request.data.get("email") or "").strip().lower()
    password = request.data.get("password")

    if not username or not name or not email or not isinstance(password, str) or not password:
        return Response(
            {"error": "Name, username, email, and password are required"},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if admin_exists(username=username) or student_exists(username=username):
        return Response(
            {"error": "Username already exists"},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if admin_exists(email=email) or student_exists(email=email):
        return Response(
            {"error": "Email already exists"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        validate_account_password(password, username, name, email)
    except DjangoValidationError as exc:
        return Response(
            {"error": " ".join(exc.messages)},
            status=status.HTTP_400_BAD_REQUEST,
        )

    verification_code = request.data.get("verification_code")
    if not _signup_code_is_valid("admin", email, verification_code):
        return Response(
            {"error": "Invalid or expired email verification code"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        admin = create_admin(username, name, email, password)
    except AccountAlreadyExists:
        return Response(
            {"error": "Username or email already exists"},
            status=status.HTTP_400_BAD_REQUEST,
        )
    except DuplicateKeyError:
        return Response(
            {"error": "Username or email already exists"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    return Response(
        {
            "message": "Admin account created. You can now log in.",
            "username": admin["username"],
            "email": admin["email"],
            "is_staff": admin["is_staff"],
            "is_superuser": admin["is_superuser"],
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def student_login(request):
    username = str(request.data.get("username") or "").strip()
    password = request.data.get("password")
    if not username or not isinstance(password, str) or not password:
        return Response(
            {"error": "Username and password required"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    student = find_student_by_username(username)
    if not student_password_matches(student, password):
        return Response(
            {"error": "Invalid credentials"},
            status=status.HTTP_401_UNAUTHORIZED,
        )
    update_student_last_login(student["_id"])

    return Response(
        {
            "id": student["_id"],
            "student_id": student["_id"],
            "username": student["username"],
            "name": student["name"],
            "email": student["email"],
        },
        status=status.HTTP_200_OK,
    )


def _save_student_face(request, account_type):
    serializer = StudentCreateSerializer(data=request.data)
    if not serializer.is_valid():
        return None, None, Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST,
        )

    uploaded_image = serializer.validated_data["face_image"]
    try:
        image_reference, encoding_bytes = save_face_image(
            uploaded_image,
            generate_face_encoding,
        )
    except ImproperlyConfigured as exc:
        return None, None, Response(
            {"error": str(exc)},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    except Exception:
        logger.exception("Face processing or storage failed for %s", account_type)
        return None, None, Response(
            {"error": "Unable to process the face photo. Please try another image."},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
    if image_reference is None:
        return None, None, Response(
            {"error": "Upload a clear photo containing exactly one face"},
            status=status.HTTP_400_BAD_REQUEST,
        )
    return serializer.validated_data, (image_reference, encoding_bytes), None


@api_view(["POST"])
@permission_classes([AllowAny])
def student_register(request):
    username = str(request.data.get("username") or "").strip()
    name = str(request.data.get("name") or "").strip()
    email = str(request.data.get("email") or "").strip().lower()
    password = request.data.get("password")

    if not username or not name or not email or not password:
        return Response(
            {"error": "Username, name, email, and password are required"},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if not isinstance(password, str) or len(password) < 6:
        return Response(
            {"error": "Password must be at least 6 characters long"},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if student_exists(username=username) or admin_exists(username=username):
        return Response(
            {"error": "Username already exists"},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if student_exists(email=email) or admin_exists(email=email):
        return Response(
            {"error": "Email already exists"},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if "face_image" not in request.FILES:
        return Response(
            {"error": "A face photo is required for attendance registration"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    verification_code = request.data.get("verification_code")
    if not _signup_code_is_valid("student", email, verification_code):
        return Response(
            {"error": "Invalid or expired email verification code"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    _, face_data, error_response = _save_student_face(
        request, "student"
    )
    if error_response:
        return error_response

    student = None
    try:
        student = create_student(
            username,
            password,
            name,
            email,
            face_image=face_data[0],
        )
        save_face_encoding(student["_id"], face_data[1])
    except (AccountAlreadyExists, DuplicateKeyError):
        delete_face_image(face_data[0])
        return Response(
            {"error": "Username or email already exists"},
            status=status.HTTP_400_BAD_REQUEST,
        )
    except Exception:
        logger.exception("Could not save student registration")
        if student:
            delete_student(student["_id"])
        delete_face_image(face_data[0])
        return Response(
            {"error": "Could not save the student account. Please try again."},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    return Response(
        {
            "message": "Student account created. You can now log in.",
            "student_id": student["_id"],
            "username": student["username"],
            "name": student["name"],
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
@permission_classes([IsAdminUser])
def admin_create_student(request):
    required_fields = ("username", "password", "name", "email")
    missing = [field for field in required_fields if not request.data.get(field)]
    if missing:
        return Response(
            {"error": f"{missing[0]} is required"},
            status=status.HTTP_400_BAD_REQUEST,
        )
    username = str(request.data.get("username")).strip()
    email = str(request.data.get("email")).strip().lower()
    if student_exists(username=username):
        return Response(
            {"error": "Username already exists"},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if student_exists(email=email):
        return Response(
            {"error": "Email already exists"},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if "face_image" not in request.FILES:
        return Response(
            {"error": "Face image is required"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    validated_data, face_data, error_response = _save_student_face(
        request, "admin-created student"
    )
    if error_response:
        return error_response
    if len(validated_data["password"]) < 6:
        delete_face_image(face_data[0])
        return Response(
            {"error": "Password must be at least 6 characters long"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    student = None
    try:
        student = create_student(
            username,
            validated_data["password"],
            validated_data["name"],
            email,
            face_image=face_data[0],
        )
        save_face_encoding(student["_id"], face_data[1])
    except (AccountAlreadyExists, DuplicateKeyError):
        delete_face_image(face_data[0])
        return Response(
            {"error": "Username or email already exists"},
            status=status.HTTP_400_BAD_REQUEST,
        )
    except Exception:
        logger.exception("Could not save admin-created student")
        if student:
            delete_student(student["_id"])
        delete_face_image(face_data[0])
        return Response(
            {"error": "Could not create the student. Please try again."},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    return Response(
        {
            "message": "Student created successfully",
            "student_id": student["_id"],
            "username": student["username"],
            "name": student["name"],
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(["GET"])
@permission_classes([AllowAny])
def get_student_details(request, student_id):
    student = find_student_by_id(student_id)
    if not student:
        return Response(
            {"error": "Student not found"},
            status=status.HTTP_404_NOT_FOUND,
        )
    return Response(
        {
            "id": student["_id"],
            "username": student["username"],
            "name": student["name"],
            "email": student["email"],
            "created_at": student["created_at"],
        },
        status=status.HTTP_200_OK,
    )


def _student_attendance_summary(student_id):
    records = attendance_records({"student_id": int(student_id)}, descending=False)
    total = len(records)
    present = sum(record["status"] == "Present" for record in records)
    absent = sum(record["status"] == "Absent" for record in records)
    return {
        "total_records": total,
        "present": present,
        "absent": absent,
        "percentage": round(present / total * 100, 2) if total else 0.0,
    }


@api_view(["GET"])
@permission_classes([IsAdminUser])
def admin_get_all_students(request):
    students = list_students()
    return Response(
        {
            "total_students": len(students),
            "students": [
                {
                    "id": student["_id"],
                    "name": student["name"],
                    "username": student["username"],
                    "email": student["email"],
                    "created_at": student["created_at"],
                    "attendance_summary": _student_attendance_summary(
                        student["_id"]
                    ),
                }
                for student in students
            ],
        },
        status=status.HTTP_200_OK,
    )


@api_view(["DELETE"])
@permission_classes([IsAdminUser])
def admin_delete_student(request, student_id):
    student = delete_student(student_id)
    if not student:
        return Response(
            {"error": "Student not found"},
            status=status.HTTP_404_NOT_FOUND,
        )
    if student.get("face_image"):
        delete_face_image(student["face_image"])
    return Response(
        {
            "message": "Student deleted successfully",
            "deleted_student": {
                "id": student["_id"],
                "name": student["name"],
                "username": student["username"],
            },
        },
        status=status.HTTP_200_OK,
    )


@api_view(["GET"])
@permission_classes([IsAdminUser])
def admin_dashboard_statistics(request):
    students = list_students(descending=False)
    records = attendance_records()
    total = len(records)
    present = sum(record["status"] == "Present" for record in records)
    absent = sum(record["status"] == "Absent" for record in records)
    return Response(
        {
            "statistics": {
                "total_students": len(students),
                "total_attendance_records": total,
                "total_present": present,
                "total_absent": absent,
                "average_attendance_percentage": (
                    round(present / total * 100, 2) if total else 0.0
                ),
            }
        },
        status=status.HTTP_200_OK,
    )


def generate_reset_code():
    return f"{secrets.randbelow(1_000_000):06d}"


def _password_reset_code_response(username, email, key, account_type):
    reset_code = generate_reset_code()
    now = timezone.now()
    save_verification_code(
        key,
        f"{account_type}-reset",
        make_password(reset_code),
        now,
        now + timedelta(minutes=15),
    )

    if settings.DEBUG:
        return Response(
            {
                "message": "Reset code generated successfully",
                "reset_code": reset_code,
                "expires_in": "15 minutes",
                "username": username,
            },
            status=status.HTTP_200_OK,
        )

    try:
        sent = send_mail(
            subject="Your attendance system password reset code",
            message=f"Your password reset code is {reset_code}. It expires in 15 minutes.",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            fail_silently=False,
        )
    except (SMTPException, OSError):
        delete_verification_code(key)
        logger.exception("Could not send %s password reset email", account_type)
        return Response(
            {"error": "Could not send the reset email. Please try again later."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    if not sent:
        delete_verification_code(key)
        return Response(
            {"error": "Could not send the reset email. Please try again later."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    return Response(
        {
            "message": "If the account exists, a reset code has been sent to its registered email address."
        },
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def admin_forgot_password(request):
    username = str(request.data.get("username") or "").strip()
    if not username:
        return Response(
            {"error": "Username is required"},
            status=status.HTTP_400_BAD_REQUEST,
        )
    admin = find_admin_by_username(username)
    if not admin:
        message = (
            "If the account exists, a reset code has been sent to its registered email address."
            if not settings.DEBUG
            else "Admin user not found"
        )
        return Response(
            {"message": message} if not settings.DEBUG else {"error": message},
            status=status.HTTP_200_OK if not settings.DEBUG else status.HTTP_404_NOT_FOUND,
        )
    key = _code_key("reset", "admin", admin["username_key"])
    return _password_reset_code_response(
        username,
        admin.get("email", ""),
        key,
        "admin",
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def admin_reset_password(request):
    username = str(request.data.get("username") or "").strip()
    reset_code = request.data.get("reset_code")
    new_password = request.data.get("new_password")
    if not username or not reset_code or not new_password:
        return Response(
            {"error": "Username, reset code, and new password are required"},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if not isinstance(new_password, str) or len(new_password) < 6:
        return Response(
            {"error": "Password must be at least 6 characters long"},
            status=status.HTTP_400_BAD_REQUEST,
        )
    admin = find_admin_by_username(username)
    if not admin:
        return Response(
            {"error": "Admin user not found"},
            status=status.HTTP_404_NOT_FOUND,
        )
    key = _code_key("reset", "admin", admin["username_key"])
    if not check_verification_code(key, reset_code, timezone.now()):
        return Response(
            {"error": "Reset code expired or invalid. Please request a new code."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    update_admin_password(admin["_id"], new_password)
    return Response(
        {
            "message": "Password reset successful. You can now login with your new password.",
            "username": username,
        },
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def student_forgot_password(request):
    username = str(request.data.get("username") or "").strip()
    if not username:
        return Response(
            {"error": "Username is required"},
            status=status.HTTP_400_BAD_REQUEST,
        )
    student = find_student_by_username(username)
    if not student:
        message = (
            "If the account exists, a reset code has been sent to its registered email address."
            if not settings.DEBUG
            else "Student not found"
        )
        return Response(
            {"message": message} if not settings.DEBUG else {"error": message},
            status=status.HTTP_200_OK if not settings.DEBUG else status.HTTP_404_NOT_FOUND,
        )
    key = _code_key("reset", "student", student["username_key"])
    return _password_reset_code_response(
        username,
        student["email"],
        key,
        "student",
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def student_reset_password(request):
    username = str(request.data.get("username") or "").strip()
    reset_code = request.data.get("reset_code")
    new_password = request.data.get("new_password")
    if not username or not reset_code or not new_password:
        return Response(
            {"error": "Username, reset code, and new password are required"},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if not isinstance(new_password, str) or len(new_password) < 6:
        return Response(
            {"error": "Password must be at least 6 characters long"},
            status=status.HTTP_400_BAD_REQUEST,
        )
    student = find_student_by_username(username)
    if not student:
        return Response(
            {"error": "Student not found"},
            status=status.HTTP_404_NOT_FOUND,
        )
    key = _code_key("reset", "student", student["username_key"])
    if not check_verification_code(key, reset_code, timezone.now()):
        return Response(
            {"error": "Reset code expired or invalid. Please request a new code."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    update_student_password(student["_id"], new_password)
    return Response(
        {
            "message": "Password reset successful. You can now login with your new password.",
            "username": username,
        },
        status=status.HTTP_200_OK,
    )
