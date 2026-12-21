import base64
import csv
from datetime import date
from io import BytesIO, StringIO

from django.http import HttpResponse
from django.utils import timezone
from pymongo.errors import DuplicateKeyError
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.response import Response

from students.models import find_student_by_id, list_students
from .models import (
    attendance_exists_for_date,
    attendance_records,
    attendance_for_student,
    create_attendance,
    get_face_encoding,
)


def _attendance_document(record):
    student = find_student_by_id(record["student_id"])
    student_data = None
    if student:
        student_data = {
            "id": student["_id"],
            "username": student["username"],
            "name": student["name"],
            "email": student["email"],
        }
    return {
        "id": record["_id"],
        "student": student_data,
        "date": record["date"],
        "time": record["time"],
        "status": record["status"],
        "confidence": record["confidence"],
    }


def _attendance_summary(records):
    total = len(records)
    present = sum(record["status"] == "Present" for record in records)
    absent = sum(record["status"] == "Absent" for record in records)
    return {
        "total": total,
        "present": present,
        "absent": absent,
        "percentage": round(present / total * 100, 2) if total else 0.0,
    }


def _record_attendance(student_id, attendance_status, confidence):
    try:
        return create_attendance(student_id, attendance_status, confidence)
    except DuplicateKeyError:
        return None


@api_view(["POST"])
@permission_classes([AllowAny])
def mark_attendance(request):
    student_id = request.data.get("student_id")
    image_data = request.data.get("image")
    if not student_id or not image_data:
        return Response(
            {"error": "student_id and image are required"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    student = find_student_by_id(student_id)
    if not student or not student.get("is_active", True):
        return Response(
            {"error": "Unauthorized: Student not found"},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    today = timezone.localdate().isoformat()
    if attendance_exists_for_date(student["_id"], today):
        return Response(
            {
                "status": "Already marked",
                "message": "Attendance already recorded for today",
                "date": today,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    encoding_record = get_face_encoding(student["_id"])
    if not encoding_record:
        return Response(
            {"error": "Face encoding not found for this student"},
            status=status.HTTP_404_NOT_FOUND,
        )

    try:
        import cv2
        import face_recognition
        import numpy as np

        if "," in image_data:
            image_data = image_data.split(",", 1)[1]
        image_bytes = base64.b64decode(image_data, validate=True)
        frame = cv2.imdecode(
            np.frombuffer(image_bytes, np.uint8),
            cv2.IMREAD_COLOR,
        )
    except (ValueError, TypeError):
        return Response(
            {"error": "Invalid image format"},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if frame is None:
        return Response(
            {"error": "Invalid image format"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        locations = face_recognition.face_locations(rgb, model="hog")
        if len(locations) != 1:
            reason = (
                "No face detected in image"
                if not locations
                else f"Multiple faces detected ({len(locations)}). Only one face allowed."
            )
            if _record_attendance(student["_id"], "Absent", 0.0) is None:
                return _already_marked(today)
            return Response(
                {"status": "Absent", "reason": reason, "confidence": 0.0},
                status=status.HTTP_400_BAD_REQUEST,
            )

        live_encodings = face_recognition.face_encodings(rgb, locations)
        if not live_encodings:
            if _record_attendance(student["_id"], "Absent", 0.0) is None:
                return _already_marked(today)
            return Response(
                {
                    "status": "Absent",
                    "reason": "Could not generate face encoding from image",
                    "confidence": 0.0,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        stored_encoding = np.frombuffer(
            encoding_record["encoding"],
            dtype=np.float64,
        )
        distance = float(
            face_recognition.face_distance(
                [stored_encoding],
                live_encodings[0],
            )[0]
        )
        confidence = round((1 - distance) * 100, 2)
        attendance_status = "Present" if distance < 0.5 else "Absent"
        if _record_attendance(student["_id"], attendance_status, confidence) is None:
            return _already_marked(today)

        if attendance_status == "Present":
            return Response(
                {
                    "status": "Present",
                    "confidence": confidence,
                    "message": "Face matched successfully",
                },
                status=status.HTTP_200_OK,
            )
        return Response(
            {
                "status": "Absent",
                "confidence": confidence,
                "message": "Face does not match. Attendance marked as Absent.",
            },
            status=status.HTTP_200_OK,
        )
    except Exception:
        return Response(
            {"error": "Error processing face recognition"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


def _already_marked(today):
    return Response(
        {
            "status": "Already marked",
            "message": "Attendance already recorded for today",
            "date": today,
        },
        status=status.HTTP_400_BAD_REQUEST,
    )


@api_view(["GET"])
@permission_classes([IsAdminUser])
def attendance_report(request, student_id=None):
    filters = {}
    student_id = student_id or request.query_params.get("student_id")
    date_filter = request.query_params.get("date")
    status_filter = request.query_params.get("status")
    start_date = request.query_params.get("start_date")
    end_date = request.query_params.get("end_date")

    if student_id:
        try:
            filters["student_id"] = int(student_id)
        except ValueError:
            return Response(
                {"error": "student_id must be an integer"},
                status=status.HTTP_400_BAD_REQUEST,
            )
    if date_filter:
        try:
            filters["date"] = date.fromisoformat(date_filter).isoformat()
        except ValueError:
            return Response(
                {"error": "date must use YYYY-MM-DD format"},
                status=status.HTTP_400_BAD_REQUEST,
            )
    date_range = {}
    try:
        if start_date:
            date_range["$gte"] = date.fromisoformat(start_date).isoformat()
        if end_date:
            date_range["$lte"] = date.fromisoformat(end_date).isoformat()
    except ValueError:
        return Response(
            {"error": "Dates must use YYYY-MM-DD format"},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if date_range:
        filters["date"] = date_range
    if status_filter:
        filters["status"] = status_filter

    records = attendance_records(filters)
    return Response(
        {
            "count": len(records),
            "data": [_attendance_document(record) for record in records],
        },
        status=status.HTTP_200_OK,
    )


@api_view(["GET"])
@permission_classes([AllowAny])
def student_attendance_history(request, student_id):
    student = find_student_by_id(student_id)
    if not student:
        return Response(
            {"error": "Student not found"},
            status=status.HTTP_404_NOT_FOUND,
        )

    records = attendance_for_student(student["_id"])
    summary = _attendance_summary(records)
    return Response(
        {
            "student": {
                "id": student["_id"],
                "name": student["name"],
                "username": student["username"],
            },
            "summary": {
                "total_records": summary["total"],
                "present": summary["present"],
                "absent": summary["absent"],
                "attendance_percentage": summary["percentage"],
            },
            "records": [_attendance_document(record) for record in records],
        },
        status=status.HTTP_200_OK,
    )


@api_view(["GET"])
@permission_classes([IsAdminUser])
def admin_attendance_dashboard(request):
    students = list_students(descending=False)
    results = []
    for student in students:
        records = attendance_for_student(student["_id"])
        summary = _attendance_summary(records)
        latest = records[0] if records else None
        last_attendance = None
        if latest:
            last_attendance = {
                "date": latest["date"],
                "time": latest["time"],
                "status": latest["status"],
                "confidence": round(latest["confidence"], 2),
            }
        results.append(
            {
                "id": student["_id"],
                "name": student["name"],
                "username": student["username"],
                "email": student["email"],
                "attendance_summary": {
                    "total_records": summary["total"],
                    "present": summary["present"],
                    "absent": summary["absent"],
                    "percentage": summary["percentage"],
                },
                "last_attendance": last_attendance,
            }
        )
    return Response(
        {"total_students": len(results), "students": results},
        status=status.HTTP_200_OK,
    )


@api_view(["GET"])
@permission_classes([IsAdminUser])
def attendance_analytics(request):
    students = list_students(descending=False)
    records = attendance_records(descending=False)
    totals = _attendance_summary(records)

    student_records = {
        student["_id"]: [] for student in students
    }
    for record in records:
        student_records.setdefault(record["student_id"], []).append(record)

    top_performers = []
    low_attendance = []
    for student in students:
        student_summary = _attendance_summary(
            student_records.get(student["_id"], [])
        )
        if not student_summary["total"]:
            continue
        item = {
            "id": student["_id"],
            "name": student["name"],
            "username": student["username"],
            "total": student_summary["total"],
            "present": student_summary["present"],
            "percentage": student_summary["percentage"],
        }
        top_performers.append(item)
        if student_summary["percentage"] < 75:
            low_attendance.append(
                {
                    **item,
                    "absent": student_summary["absent"],
                }
            )

    top_performers.sort(key=lambda item: item["percentage"], reverse=True)
    low_attendance.sort(key=lambda item: item["percentage"])

    current_month = timezone.localdate().replace(day=1)
    monthly_trend = []
    for offset in range(5, -1, -1):
        month_index = current_month.month - offset
        year = current_month.year
        while month_index <= 0:
            month_index += 12
            year -= 1
        month_key = f"{year:04d}-{month_index:02d}"
        month_records = [record for record in records if record["date"].startswith(month_key)]
        month_summary = _attendance_summary(month_records)
        month_date = date(year, month_index, 1)
        monthly_trend.append(
            {
                "month": month_date.strftime("%b %Y"),
                "totalRecords": month_summary["total"],
                "present": month_summary["present"],
                "absent": month_summary["absent"],
            }
        )

    return Response(
        {
            "overview": {
                "totalStudents": len(students),
                "totalRecords": totals["total"],
                "totalPresent": totals["present"],
                "totalAbsent": totals["absent"],
                "averageAttendance": totals["percentage"],
            },
            "topPerformers": top_performers[:10],
            "lowAttendance": low_attendance,
            "monthlyTrend": monthly_trend,
        },
        status=status.HTTP_200_OK,
    )


@api_view(["GET"])
@permission_classes([IsAdminUser])
def export_attendance(request):
    export_format = request.query_params.get("format", "csv").lower()
    filters = {}
    student_id = request.query_params.get("student_id")
    start_date = request.query_params.get("start_date")
    end_date = request.query_params.get("end_date")

    if student_id:
        try:
            filters["student_id"] = int(student_id)
        except ValueError:
            return Response(
                {"error": "student_id must be an integer"},
                status=status.HTTP_400_BAD_REQUEST,
            )
    try:
        if start_date:
            start_date = date.fromisoformat(start_date).isoformat()
        if end_date:
            end_date = date.fromisoformat(end_date).isoformat()
    except ValueError:
        return Response(
            {"error": "Dates must use YYYY-MM-DD format"},
            status=status.HTTP_400_BAD_REQUEST,
        )
    date_range = {}
    if start_date:
        date_range["$gte"] = start_date
    if end_date:
        date_range["$lte"] = end_date
    if date_range:
        filters["date"] = date_range

    records = attendance_records(filters)
    rows = []
    for record in records:
        student = find_student_by_id(record["student_id"])
        rows.append(
            [
                record["_id"],
                student["name"] if student else "",
                student["username"] if student else "",
                student["email"] if student else "",
                record["date"],
                record["time"],
                record["status"],
                round(record["confidence"], 2),
            ]
        )
    headers = [
        "ID",
        "Student Name",
        "Username",
        "Email",
        "Date",
        "Time",
        "Status",
        "Confidence (%)",
    ]

    if export_format == "csv":
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow(headers)
        writer.writerows(rows)
        response = HttpResponse(output.getvalue(), content_type="text/csv")
        response["Content-Disposition"] = (
            f'attachment; filename="attendance_report_{timezone.localdate()}.csv"'
        )
        return response

    if export_format == "excel":
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill

        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = "Attendance Report"
        header_fill = PatternFill(
            start_color="366092",
            end_color="366092",
            fill_type="solid",
        )
        for column, header in enumerate(headers, 1):
            cell = worksheet.cell(row=1, column=column, value=header)
            cell.fill = header_fill
            cell.font = Font(bold=True, color="FFFFFF", size=12)
            cell.alignment = Alignment(horizontal="center", vertical="center")
        for row_number, row in enumerate(rows, 2):
            for column, value in enumerate(row, 1):
                worksheet.cell(row=row_number, column=column, value=value)
            worksheet.cell(row=row_number, column=7).font = Font(
                color="27AE60" if row[6] == "Present" else "E74C3C",
                bold=True,
            )
        for column in worksheet.columns:
            width = min(max(len(str(cell.value or "")) for cell in column) + 2, 50)
            worksheet.column_dimensions[column[0].column_letter].width = width
        output = BytesIO()
        workbook.save(output)
        response = HttpResponse(
            output.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = (
            f'attachment; filename="attendance_report_{timezone.localdate()}.xlsx"'
        )
        return response

    return Response(
        {"error": "Invalid format. Use 'csv' or 'excel'"},
        status=status.HTTP_400_BAD_REQUEST,
    )
