from django.urls import path
from .views import (
    mark_attendance,
    attendance_report,
    student_attendance_history,
    admin_attendance_dashboard,
    attendance_analytics,
    export_attendance
)

urlpatterns = [
    path('mark/', mark_attendance, name='mark_attendance'),
    path('report/', attendance_report, name='attendance_report'),
    path('report/<int:student_id>/', attendance_report, name='attendance_report_for_student'),
    path('student/<int:student_id>/history/', student_attendance_history, name='student_attendance_history'),
    path('admin/dashboard/', admin_attendance_dashboard, name='admin_attendance_dashboard'),
    path('analytics/', attendance_analytics, name='attendance_analytics'),
    path('export/', export_attendance, name='export_attendance'),
]
