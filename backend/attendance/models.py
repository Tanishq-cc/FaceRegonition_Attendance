from django.db import models
from students.models import Student

class FaceEncoding(models.Model):
    student = models.OneToOneField(
        Student,
        on_delete=models.CASCADE,
        db_column="student_id"
    )
    encoding = models.BinaryField()

    class Meta:
        db_table = "face_encodings"


class Attendance(models.Model):
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        db_column="student_id"
    )
    date = models.DateField(auto_now_add=True)
    time = models.TimeField(auto_now_add=True)
    status = models.CharField(max_length=10)
    confidence = models.FloatField()

    class Meta:
        db_table = "attendance"
        unique_together = ("student", "date")
