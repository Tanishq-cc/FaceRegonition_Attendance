from rest_framework import serializers
from .models import Student


class StudentCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating new student with face image.
    """
    class Meta:
        model = Student
        fields = ["username", "password", "name", "email", "face_image"]


class StudentBasicSerializer(serializers.ModelSerializer):
    """
    Minimal student info for references in other endpoints.
    """
    class Meta:
        model = Student
        fields = ['id', 'username', 'name', 'email']


class StudentListSerializer(serializers.ModelSerializer):
    """
    Complete student info for admin list/table view.
    Includes timestamps for registration date display.
    """
    class Meta:
        model = Student
        fields = ['id', 'name', 'username', 'email', 'created_at']
        read_only_fields = ['id', 'created_at']


class StudentAttendanceSummarySerializer(serializers.ModelSerializer):
    """
    Student info with attendance statistics for dashboard.
    Used in the admin monitoring panel.
    
    Expected output:
    {
        "id": 1,
        "name": "John Doe",
        "username": "john_doe",
        "email": "john@example.com",
        "created_at": "2024-01-15T10:30:00Z",
        "attendance_summary": {
            "total_records": 20,
            "present": 18,
            "absent": 2,
            "percentage": 90.0
        }
    }
    """
    
    attendance_summary = serializers.SerializerMethodField()
    
    def get_attendance_summary(self, obj):
        """
        Calculate attendance metrics for this student.
        Handler for missing/zero attendance records.
        """
        from attendance.models import Attendance
        
        records = Attendance.objects.filter(student=obj)
        total = records.count()
        present = records.filter(status="Present").count()
        absent = records.filter(status="Absent").count()
        percentage = round((present / total * 100), 2) if total > 0 else 0.0
        
        return {
            "total_records": total,
            "present": present,
            "absent": absent,
            "percentage": percentage
        }
    
    class Meta:
        model = Student
        fields = ['id', 'name', 'username', 'email', 'created_at', 'attendance_summary']
        read_only_fields = ['id', 'created_at']


