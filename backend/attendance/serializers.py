from rest_framework import serializers
from .models import Attendance
from students.models import Student


class StudentBasicSerializer(serializers.ModelSerializer):
    """
    Minimal student info for attendance records.
    """
    class Meta:
        model = Student
        fields = ['id', 'username', 'name', 'email']


class AttendanceSerializer(serializers.ModelSerializer):
    """
    Complete attendance record with student details.
    """
    student = StudentBasicSerializer(read_only=True)
    
    class Meta:
        model = Attendance
        fields = ['id', 'student', 'date', 'time', 'status', 'confidence']
        ordering = ['-date', '-time']

