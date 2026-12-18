from django.urls import path
from .views import (
    student_login,
    student_register,
    send_student_verification_code,
    admin_login,
    admin_register,
    send_admin_verification_code,
    admin_create_student,
    get_student_details,
    admin_get_all_students,
    admin_delete_student,
    admin_dashboard_statistics,
    admin_forgot_password,
    admin_reset_password,
    student_forgot_password,
    student_reset_password
)

urlpatterns = [
    path("login/", student_login, name="student_login"),
    path("register/", student_register, name="student_register"),
    path("register/send-verification-code/", send_student_verification_code, name="student_send_verification_code"),
    path("admin/login/", admin_login, name="admin_login"),
    path("admin/register/", admin_register, name="admin_register"),
    path("admin/register/send-verification-code/", send_admin_verification_code, name="admin_send_verification_code"),
    path("admin/create-student/", admin_create_student, name="admin_create_student"),
    path("admin/students/", admin_get_all_students, name="admin_get_all_students"),
    path("admin/statistics/", admin_dashboard_statistics, name="admin_dashboard_statistics"),
    path("admin/delete/<int:student_id>/", admin_delete_student, name="admin_delete_student"),
    path("<int:student_id>/", get_student_details, name="get_student_details"),
    
    # Forgot Password - Admin
    path("admin/forgot-password/", admin_forgot_password, name="admin_forgot_password"),
    path("admin/reset-password/", admin_reset_password, name="admin_reset_password"),
    
    # Forgot Password - Student
    path("forgot-password/", student_forgot_password, name="student_forgot_password"),
    path("reset-password/", student_reset_password, name="student_reset_password"),
]
