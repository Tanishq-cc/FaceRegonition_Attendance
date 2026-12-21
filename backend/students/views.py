import hashlib
import logging
import os
import secrets
from datetime import timedelta
from smtplib import SMTPException

from django.conf import settings
from django.contrib.auth import authenticate, login
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.cache import cache
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.middleware.csrf import get_token
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework import status
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import AccessToken
from .models import SignupVerificationCode, Student
from .serializers import StudentCreateSerializer
from attendance.models import FaceEncoding
from ai.face_service import generate_face_encoding

logger = logging.getLogger(__name__)

SIGNUP_CODE_TTL = 600
SIGNUP_CODE_COOLDOWN = 60
SIGNUP_CODE_MAX_ATTEMPTS = 5


def _signup_email_hash(email):
    return hashlib.sha256(email.encode("utf-8")).hexdigest()


def _send_signup_verification_code(request, account_type):
    email = str(request.data.get("email") or "").strip().lower()
    try:
        validate_email(email)
    except DjangoValidationError:
        return Response(
            {"error": "Enter a valid email address"},
            status=status.HTTP_400_BAD_REQUEST
        )

    if settings.EMAIL_BACKEND.endswith("smtp.EmailBackend") and not all((
        settings.EMAIL_HOST,
        settings.EMAIL_HOST_USER,
        settings.EMAIL_HOST_PASSWORD,
    )):
        return Response(
            {"error": "Email delivery is not configured on the server"},
            status=status.HTTP_503_SERVICE_UNAVAILABLE
        )

    now = timezone.now()
    code = f"{secrets.randbelow(1_000_000):06d}"
    email_hash = _signup_email_hash(email)
    with transaction.atomic():
        SignupVerificationCode.objects.filter(expires_at__lte=now).delete()
        try:
            verification, created = SignupVerificationCode.objects.get_or_create(
                account_type=account_type,
                email_hash=email_hash,
                defaults={
                    "encoded_code": make_password(code),
                    "created_at": now,
                    "expires_at": now + timedelta(seconds=SIGNUP_CODE_TTL),
                },
            )
        except IntegrityError:
            return Response(
                {"error": "Could not create a verification code. Please try again."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        if not created:
            verification = SignupVerificationCode.objects.select_for_update().get(
                pk=verification.pk
            )
            if verification.created_at > now - timedelta(seconds=SIGNUP_CODE_COOLDOWN):
                return Response(
                    {"error": "Please wait a minute before requesting another code"},
                    status=status.HTTP_429_TOO_MANY_REQUESTS
                )
            verification.encoded_code = make_password(code)
            verification.created_at = now
            verification.expires_at = now + timedelta(seconds=SIGNUP_CODE_TTL)
            verification.attempts = 0
            verification.save(update_fields=[
                "encoded_code", "created_at", "expires_at", "attempts"
            ])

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
        verification.delete()
        return Response(
            {"error": "Could not send the verification email. Please try again later."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE
        )

    if sent != 1:
        verification.delete()
        return Response(
            {"error": "Could not send the verification email. Please try again later."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE
        )

    return Response(
        {"message": "If this email can be registered, a verification code has been sent."},
        status=status.HTTP_200_OK
    )


def _signup_code_is_valid(account_type, email, supplied_code):
    if (
        not isinstance(supplied_code, str)
        or len(supplied_code) != 6
        or not supplied_code.isdigit()
    ):
        return False

    with transaction.atomic():
        record = SignupVerificationCode.objects.select_for_update().filter(
            account_type=account_type,
            email_hash=_signup_email_hash(email),
        ).first()
        if record is None:
            return False

        if record.expires_at <= timezone.now() or record.attempts >= SIGNUP_CODE_MAX_ATTEMPTS:
            record.delete()
            return False

        if check_password(supplied_code, record.encoded_code):
            record.delete()
            return True

        record.attempts += 1
        if record.attempts >= SIGNUP_CODE_MAX_ATTEMPTS:
            record.delete()
        else:
            record.save(update_fields=["attempts"])
        return False


@api_view(["POST"])
@permission_classes([AllowAny])
def send_student_verification_code(request):
    return _send_signup_verification_code(request, "student")


@api_view(["POST"])
@permission_classes([AllowAny])
def send_admin_verification_code(request):
    return _send_signup_verification_code(request, "admin")


# =========================
# ADMIN AUTHENTICATION
# =========================
@api_view(["POST"])
@permission_classes([AllowAny])
@csrf_exempt
def admin_login(request):
    """
    Admin login using Django's built-in auth_user table.
    Only staff accounts can access the admin application.
    """
    username = request.data.get("username")
    password = request.data.get("password")

    if not username or not password:
        return Response(
            {"error": "Username and password required"},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        user = authenticate(username=username, password=password)
        if user is None:
            return Response(
                {"error": "Invalid credentials"},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        if not user.is_staff:
            return Response(
                {"error": "Admin access required"},
                status=status.HTTP_403_FORBIDDEN
            )

        login(request, user)
        csrf_token = get_token(request)

        resp_data = {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "is_staff": user.is_staff,
            "is_superuser": user.is_superuser,
            "access": str(AccessToken.for_user(user)),
        }

        response = Response(resp_data, status=status.HTTP_200_OK)
        if csrf_token:
            # Set cookie for frontend to read and send back in X-CSRFToken header
            response.set_cookie('csrftoken', csrf_token)

        return response

    except Exception as e:
        return Response(
            {"error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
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
            status=status.HTTP_400_BAD_REQUEST
        )

    if User.objects.filter(username__iexact=username).exists():
        return Response(
            {"error": "Username already exists"},
            status=status.HTTP_400_BAD_REQUEST
        )

    if User.objects.filter(email__iexact=email).exists():
        return Response(
            {"error": "Email already exists"},
            status=status.HTTP_400_BAD_REQUEST
        )

    user = User(username=username, first_name=name, email=email, is_staff=True)
    try:
        User._meta.get_field("username").clean(username, user)
        User._meta.get_field("first_name").clean(name, user)
        User._meta.get_field("email").clean(email, user)
        validate_password(password, user=user)
    except DjangoValidationError as exc:
        return Response(
            {"error": " ".join(exc.messages)},
            status=status.HTTP_400_BAD_REQUEST
        )

    verification_code = request.data.get("verification_code")
    if not _signup_code_is_valid("admin", email, verification_code):
        return Response(
            {"error": "Invalid or expired email verification code"},
            status=status.HTTP_400_BAD_REQUEST
        )

    user.set_password(password)
    user.save()
    return Response(
        {
            "message": "Admin account created. You can now log in.",
            "username": user.username,
            "email": user.email,
            "is_staff": user.is_staff,
            "is_superuser": user.is_superuser,
        },
        status=status.HTTP_201_CREATED
    )


# =========================
# STUDENT LOGIN (FINAL)
# =========================
@api_view(["POST"])
@permission_classes([AllowAny])
def student_login(request):
    """
    Student login using custom Student model.
    Username and password must match in students table.
    """
    username = request.data.get("username")
    password = request.data.get("password")

    if not username or not password:
        return Response(
            {"error": "Username and password required"},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        student = Student.objects.get(username=username)
    except Student.DoesNotExist:
        return Response(
            {"error": "Invalid credentials"},
            status=status.HTTP_401_UNAUTHORIZED
        )

    if not student.check_password(password):
        return Response(
            {"error": "Invalid credentials"},
            status=status.HTTP_401_UNAUTHORIZED
        )

    return Response({
        "id": student.id,
        "student_id": student.id,  # Include student_id for compatibility
        "username": student.username,
        "name": student.name,
        "email": student.email
    }, status=status.HTTP_200_OK)


# =========================
# STUDENT SELF-REGISTRATION
# =========================
@api_view(["POST"])
@permission_classes([AllowAny])
def student_register(request):
    username = str(request.data.get("username", "")).strip()
    name = str(request.data.get("name", "")).strip()
    email = str(request.data.get("email", "")).strip().lower()
    password = request.data.get("password", "")

    if not username or not name or not email or not password:
        return Response(
            {"error": "Username, name, email, and password are required"},
            status=status.HTTP_400_BAD_REQUEST
        )

    if len(password) < 6:
        return Response(
            {"error": "Password must be at least 6 characters long"},
            status=status.HTTP_400_BAD_REQUEST
        )

    if Student.objects.filter(username__iexact=username).exists():
        return Response(
            {"error": "Username already exists"},
            status=status.HTTP_400_BAD_REQUEST
        )

    if Student.objects.filter(email__iexact=email).exists():
        return Response(
            {"error": "Email already exists"},
            status=status.HTTP_400_BAD_REQUEST
        )

    if "face_image" not in request.FILES:
        return Response(
            {"error": "A face photo is required for attendance registration"},
            status=status.HTTP_400_BAD_REQUEST
        )

    registration_data = request.data.copy()
    registration_data.update({
        "username": username,
        "name": name,
        "email": email,
    })
    serializer = StudentCreateSerializer(data=registration_data)

    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    verification_code = request.data.get("verification_code")
    if not _signup_code_is_valid("student", email, verification_code):
        return Response(
            {"error": "Invalid or expired email verification code"},
            status=status.HTTP_400_BAD_REQUEST
        )

    student = serializer.save()
    face_image = student.face_image

    try:
        encoding = generate_face_encoding(face_image.path)
        if encoding is None:
            student.delete()
            face_image.delete(save=False)
            return Response(
                {"error": "Upload a clear photo containing exactly one face"},
                status=status.HTTP_400_BAD_REQUEST
            )

        FaceEncoding.objects.create(
            student=student,
            encoding=encoding.tobytes()
        )
    except Exception:
        logger.exception("Face registration failed for student %s", username)
        student.delete()
        face_image.delete(save=False)
        return Response(
            {"error": "Unable to process the face photo. Please try another image."},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

    return Response(
        {
            "message": "Student account created. You can now log in.",
            "student_id": student.id,
            "username": student.username,
            "name": student.name,
        },
        status=status.HTTP_201_CREATED
    )


# ===================================
# ADMIN CREATE STUDENT + FACE REGISTER
# ===================================
@api_view(["POST"])
@permission_classes([IsAdminUser])
def admin_create_student(request):
    """
    Admin endpoint to create a new student with face encoding.
    
    Required fields:
    - username (unique)
    - password (will be hashed)
    - name
    - email
    - face_image (multipart file)
    
    Validations:
    - Image must contain exactly ONE face
    - Duplicate username check
    - All fields required
    
    Requires a logged-in staff account to create a student.
    """
    
    # Validate required fields
    required_fields = ["username", "password", "name", "email"]
    for field in required_fields:
        if not request.data.get(field):
            return Response(
                {"error": f"{field} is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

    # Check if student already exists
    if Student.objects.filter(username=request.data.get("username")).exists():
        return Response(
            {"error": "Username already exists"},
            status=status.HTTP_400_BAD_REQUEST
        )

    # Validate face image
    if "face_image" not in request.FILES:
        return Response(
            {"error": "Face image is required"},
            status=status.HTTP_400_BAD_REQUEST
        )

    serializer = StudentCreateSerializer(data=request.data)

    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    # Create student (password will auto-hash via save() method)
    student = serializer.save()

    # Generate and validate face encoding
    image_path = student.face_image.path
    
    try:
        encoding = generate_face_encoding(image_path)

        if encoding is None:
            student.delete()
            return Response(
                {
                    "error": "Invalid face image. Please ensure:",
                    "details": [
                        "Image contains exactly ONE clear face",
                        "Face is visible and not obscured",
                        "Image is well-lit"
                    ]
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Store face encoding in database
        FaceEncoding.objects.create(
            student=student,
            encoding=encoding.tobytes()
        )

        return Response({
            "message": "Student created successfully",
            "student_id": student.id,
            "username": student.username,
            "name": student.name
        }, status=status.HTTP_201_CREATED)

    except Exception as e:
        student.delete()
        return Response(
            {"error": f"Error processing face image: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


# ===================================
# GET STUDENT DETAILS
# ===================================
@api_view(["GET"])
def get_student_details(request, student_id):
    """
    Get student details (accessible to the student themselves).
    """
    try:
        student = Student.objects.get(id=student_id)
        return Response({
            "id": student.id,
            "username": student.username,
            "name": student.name,
            "email": student.email,
            "created_at": student.created_at
        }, status=status.HTTP_200_OK)
    except Student.DoesNotExist:
        return Response(
            {"error": "Student not found"},
            status=status.HTTP_404_NOT_FOUND
        )


# ====================================================================
# ADMIN DASHBOARD - STUDENT MANAGEMENT
# ====================================================================
@api_view(["GET"])
@permission_classes([IsAdminUser])
def admin_get_all_students(request):
    """
    Fetch all students with attendance summary for admin dashboard.
    
    Features:
    - Returns all registered students
    - Includes attendance statistics per student
    - Handles students with zero attendance records
    - Ordered by student ID for consistency
    
    Response Format:
    {
        "total_students": int,
        "students": [
            {
                "id": int,
                "name": str,
                "username": str,
                "email": str,
                "created_at": datetime,
                "attendance_summary": {
                    "total_records": int,
                    "present": int,
                    "absent": int,
                    "percentage": float
                }
            }
        ]
    }
    """
    try:
        from .serializers import StudentAttendanceSummarySerializer
        
        # Fetch all students ordered by creation date (newest first)
        students = Student.objects.all().order_by('-created_at')
        serializer = StudentAttendanceSummarySerializer(students, many=True)
        
        return Response({
            "total_students": students.count(),
            "students": serializer.data
        }, status=status.HTTP_200_OK)
    
    except Exception as e:
        return Response(
            {"error": f"Error fetching students: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(["DELETE"])
@permission_classes([IsAdminUser])
def admin_delete_student(request, student_id):
    """
    Delete a student and all related records (attendance, face encoding).
    
    Safety Features:
    - Requires explicit student_id in URL
    - Cascading delete handles related records
    - Returns confirmation with deleted data
    
    Cascade Behavior:
    - Deletion of student ALSO deletes:
      * All attendance records for this student
      * Face encoding record for this student
      * Face image from file system
    
    Response on Success:
    {
        "message": "Student deleted successfully",
        "deleted_student": {
            "id": int,
            "name": str,
            "username": str
        }
    }
    """
    try:
        student = Student.objects.get(id=student_id)
        deleted_data = {
            "id": student.id,
            "name": student.name,
            "username": student.username
        }
        
        # Delete student (cascade delete handles attendance & face encoding)
        student.delete()
        
        return Response({
            "message": "Student deleted successfully",
            "deleted_student": deleted_data
        }, status=status.HTTP_200_OK)
    
    except Student.DoesNotExist:
        return Response(
            {"error": "Student not found"},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        return Response(
            {"error": f"Error deleting student: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(["GET"])
@permission_classes([IsAdminUser])
def admin_dashboard_statistics(request):
    """
    Fetch global attendance statistics for admin dashboard.
    
    Provides:
    - Total number of students
    - Total attendance records across all students
    - Total present count
    - Total absent count
    - Average attendance percentage
    
    Response Format:
    {
        "statistics": {
            "total_students": int,
            "total_attendance_records": int,
            "total_present": int,
            "total_absent": int,
            "average_attendance_percentage": float
        }
    }
    """
    try:
        from attendance.models import Attendance
        
        total_students = Student.objects.count()
        all_records = Attendance.objects.all()
        total_records = all_records.count()
        total_present = all_records.filter(status="Present").count()
        total_absent = all_records.filter(status="Absent").count()
        
        # Calculate average percentage
        avg_percentage = 0.0
        if total_students > 0 and total_records > 0:
            avg_percentage = round((total_present / total_records * 100), 2)
        
        return Response({
            "statistics": {
                "total_students": total_students,
                "total_attendance_records": total_records,
                "total_present": total_present,
                "total_absent": total_absent,
                "average_attendance_percentage": avg_percentage
            }
        }, status=status.HTTP_200_OK)
    
    except Exception as e:
        return Response(
            {"error": f"Error fetching statistics: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


# =========================
# FORGOT PASSWORD - ADMIN
# =========================
def generate_reset_code():
    """Generate a 6-digit reset code"""
    return f"{secrets.randbelow(1_000_000):06d}"


def _password_reset_code_response(username, email, cache_key, account_type):
    reset_code = generate_reset_code()
    cache.set(cache_key, reset_code, timeout=900)

    if settings.DEBUG:
        return Response({
            "message": "Reset code generated successfully",
            "reset_code": reset_code,
            "expires_in": "15 minutes",
            "username": username,
        }, status=status.HTTP_200_OK)

    try:
        sent = send_mail(
            subject="Your attendance system password reset code",
            message=f"Your password reset code is {reset_code}. It expires in 15 minutes.",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            fail_silently=False,
        )
    except (SMTPException, OSError):
        cache.delete(cache_key)
        logger.exception("Could not send %s password reset email", account_type)
        return Response(
            {"error": "Could not send the reset email. Please try again later."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    if not sent:
        cache.delete(cache_key)
        logger.error("Could not send %s password reset email", account_type)
        return Response(
            {"error": "Could not send the reset email. Please try again later."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    return Response(
        {"message": "If the account exists, a reset code has been sent to its registered email address."},
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def admin_forgot_password(request):
    """
    Admin forgot password - Step 1: Generate reset code
    
    Request: {"username": "admin_username"}
    Response: {"message": "Reset code generated", "reset_code": "123456"}
    
    Note: In production, send reset_code via email. For development, it's returned in response.
    """
    username = request.data.get("username")
    
    if not username:
        return Response(
            {"error": "Username is required"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        user = User.objects.get(username=username, is_staff=True)
        cache_key = f"admin_reset_{username}"
        return _password_reset_code_response(
            username,
            user.email,
            cache_key,
            "admin",
        )
    except User.DoesNotExist:
        if not settings.DEBUG:
            return Response(
                {"message": "If the account exists, a reset code has been sent to its registered email address."},
                status=status.HTTP_200_OK,
            )
        return Response(
            {"error": "Admin user not found"},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        return Response(
            {"error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(["POST"])
@permission_classes([AllowAny])
def admin_reset_password(request):
    """
    Admin reset password - Step 2: Verify code and set new password
    
    Request: {
        "username": "admin_username",
        "reset_code": "123456",
        "new_password": "newpassword123"
    }
    """
    username = request.data.get("username")
    reset_code = request.data.get("reset_code")
    new_password = request.data.get("new_password")
    
    if not all([username, reset_code, new_password]):
        return Response(
            {"error": "Username, reset code, and new password are required"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    if len(new_password) < 6:
        return Response(
            {"error": "Password must be at least 6 characters long"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        user = User.objects.get(username=username, is_staff=True)
        cache_key = f"admin_reset_{username}"
        stored_code = cache.get(cache_key)
        
        if not stored_code:
            return Response(
                {"error": "Reset code expired or invalid. Please request a new code."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if stored_code != reset_code:
            return Response(
                {"error": "Invalid reset code"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Reset password
        user.set_password(new_password)
        user.save()
        
        # Delete used reset code
        cache.delete(cache_key)
        
        logger.info(f"Password reset successful for admin '{username}'")
        
        return Response({
            "message": "Password reset successful. You can now login with your new password.",
            "username": username
        }, status=status.HTTP_200_OK)
        
    except User.DoesNotExist:
        return Response(
            {"error": "Admin user not found"},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        return Response(
            {"error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


# =========================
# FORGOT PASSWORD - STUDENT
# =========================
@api_view(["POST"])
@permission_classes([AllowAny])
def student_forgot_password(request):
    """
    Student forgot password - Step 1: Generate reset code
    
    Request: {"username": "student_username"}
    Response: {"message": "Reset code generated", "reset_code": "123456"}
    """
    username = request.data.get("username")
    
    if not username:
        return Response(
            {"error": "Username is required"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        student = Student.objects.get(username=username)
        cache_key = f"student_reset_{username}"
        return _password_reset_code_response(
            username,
            student.email,
            cache_key,
            "student",
        )
    except Student.DoesNotExist:
        if not settings.DEBUG:
            return Response(
                {"message": "If the account exists, a reset code has been sent to its registered email address."},
                status=status.HTTP_200_OK,
            )
        return Response(
            {"error": "Student not found"},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        return Response(
            {"error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(["POST"])
@permission_classes([AllowAny])
def student_reset_password(request):
    """
    Student reset password - Step 2: Verify code and set new password
    
    Request: {
        "username": "student_username",
        "reset_code": "123456",
        "new_password": "newpassword123"
    }
    """
    username = request.data.get("username")
    reset_code = request.data.get("reset_code")
    new_password = request.data.get("new_password")
    
    if not all([username, reset_code, new_password]):
        return Response(
            {"error": "Username, reset code, and new password are required"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    if len(new_password) < 6:
        return Response(
            {"error": "Password must be at least 6 characters long"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        # Verify reset code from cache
        cache_key = f"student_reset_{username}"
        stored_code = cache.get(cache_key)
        
        if not stored_code:
            return Response(
                {"error": "Reset code expired or invalid. Please request a new code."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if stored_code != reset_code:
            return Response(
                {"error": "Invalid reset code"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Reset password
        student = Student.objects.get(username=username)
        student.set_password(new_password)
        student.save()
        
        # Delete used reset code
        cache.delete(cache_key)
        
        logger.info(f"Password reset successful for student '{username}'")
        
        return Response({
            "message": "Password reset successful. You can now login with your new password.",
            "username": username
        }, status=status.HTTP_200_OK)
        
    except Student.DoesNotExist:
        return Response(
            {"error": "Student not found"},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        return Response(
            {"error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
